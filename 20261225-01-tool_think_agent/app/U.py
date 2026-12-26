
import random
import threading
import time
from concurrent.futures import TimeoutError as FutureTimeoutError
from enum import Enum

import requests
from app.tools.thread_pool import get_tool_executor


# ============================================================
# 1. Timeout
# ============================================================
def invoke_with_timeout(tool, args: dict, timeout: float = 10):
    """在线程池中执行工具，超过指定时间抛出 TimeoutError。"""

    if timeout <= 0:
        raise ValueError("timeout 必须大于 0")

    # 根据工具名称选择独立线程池
    _executor = get_tool_executor(tool)

    if hasattr(tool, "invoke"):
        future = _executor.submit(tool.invoke, args)
    else:
        future = _executor.submit(tool, **args)

    try:
        return future.result(timeout=timeout)

    except FutureTimeoutError as exc:

        # Future 已经完成，说明 TimeoutError 来自工具本身。
        if future.done():
            return future.result()

        # 尝试取消任务
        cancelled = future.cancel()

        if cancelled:
            raise TimeoutError(
                f"工具等待执行超过 {timeout} 秒，任务已取消"
            ) from exc

         # 任务已经开始执行，无法通过 Future.cancel() 终止。
        raise TimeoutError(
            f"工具执行超过 {timeout} 秒，触发超时"
        ) from exc


# ============================================================
# 2. 异常分类
# ============================================================

def is_retryable_exception(exc: Exception) -> bool:
    """判断异常是否允许重试。"""

    # Python 内置超时异常
    if isinstance(exc, TimeoutError):
        return True

    # requests 网络异常
    if isinstance(
        exc,
        (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
        ),
    ):
        return True

    # HTTP 状态码
    response = getattr(exc, "response", None)
    status_code = getattr(response, "status_code", None)

    if status_code is not None:

        # 限流、服务端错误允许重试
        if status_code == 429 or status_code >= 500:
            return True

        # 其他 4xx 不重试
        if 400 <= status_code < 500:
            return False

    # 未知异常默认不重试
    return False


# ============================================================
# 3. Circuit Breaker
# ============================================================

class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitOpenError(Exception):
    """熔断器打开时拒绝请求。"""


class CircuitBreaker:

    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout: float = 10,
    ):
        if failure_threshold <= 0:
            raise ValueError("failure_threshold 必须大于 0")

        if recovery_timeout <= 0:
            raise ValueError("recovery_timeout 必须大于 0")

        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout

        self.failure_count = 0
        self.last_failure_time = None
        self.state = CircuitState.CLOSED

        # 保护熔断器内部状态
        self._lock = threading.Lock()

    def call(self, func, *args, **kwargs):

        is_probe = False

        # 1. 检查状态并决定是否允许请求
        with self._lock:

            if self.state == CircuitState.OPEN:

                elapsed = (
                    time.monotonic() - self.last_failure_time
                )

                if elapsed < self.recovery_timeout:
                    raise CircuitOpenError(
                        "Circuit Breaker 已熔断，拒绝请求"
                    )

                # 只有一个线程能够完成这个状态转换
                self.state = CircuitState.HALF_OPEN
                is_probe = True

                print("熔断器进入 HALF_OPEN，尝试恢复……")

            elif self.state == CircuitState.HALF_OPEN:

                # 已经有一个线程在进行恢复探测
                raise CircuitOpenError(
                    "恢复探测正在进行，拒绝其他请求"
                )

        # 2. 锁外执行实际工具，避免阻塞其他线程
        try:
            result = func(*args, **kwargs)

        except Exception as exc:

            with self._lock:

                retryable = is_retryable_exception(exc)

                if is_probe:

                    if retryable:
                        # 恢复探测失败，重新熔断
                        self.state = CircuitState.OPEN
                        self.last_failure_time = time.monotonic()

                        print("恢复探测失败，重新打开熔断器")

                    else:
                        # 业务错误或未知错误不代表服务不可用
                        self.state = CircuitState.CLOSED
                        self.failure_count = 0
                        self.last_failure_time = None

                elif self.state == CircuitState.CLOSED:

                    if retryable:
                        self.failure_count += 1

                        if (
                            self.failure_count
                            >= self.failure_threshold
                        ):
                            self.state = CircuitState.OPEN
                            self.last_failure_time = time.monotonic()

                            print("熔断器打开，暂停请求")

                    else:
                        # 不可重试异常不累计熔断次数
                        self.failure_count = 0

            raise

        else:

            with self._lock:

                if is_probe:
                    self.state = CircuitState.CLOSED
                    self.failure_count = 0
                    self.last_failure_time = None

                    print("恢复探测成功，熔断器关闭")

                elif self.state == CircuitState.CLOSED:
                    self.failure_count = 0

            return result


# ============================================================
# 4. Retry
# ============================================================

def invoke_with_retry(
    tool,
    args: dict,
    max_retries: int = 2,
    base_delay: float = 1,
    max_delay: float = 8,
    breaker: CircuitBreaker | None = None,
):
    """
    执行工具并按策略重试。

    max_retries=0：执行 1 次
    max_retries=1：最多执行 2 次
    max_retries=2：最多执行 3 次
    Circuit Breaker 统计一次完整逻辑调用的最终结果。
    """

    if max_retries < 0:
        raise ValueError("max_retries 不能小于 0")

    if base_delay < 0 or max_delay < 0:
        raise ValueError("重试等待时间不能小于 0")

    def retry_operation():
        # 重试次数 + 首次执行次数
        for attempt in range(1, max_retries + 2):
            try:
                return tool.invoke(args)
            except CircuitOpenError:
                raise
            except Exception as exc:
                print(
                    f"第 {attempt} 次执行失败："
                    f"{type(exc).__name__}: {exc}"
                )
                # 不可重试，直接抛出
                if not is_retryable_exception(exc):
                    raise

                # 已经达到最大尝试次数
                if attempt > max_retries:
                    raise

                # 指数退避：1、2、4、8……
                delay = min(
                    base_delay * (2 ** (attempt - 1)),
                    max_delay,
                )

                # 随机抖动：在 70%～100% 的等待时间之间随机选择
                actual_delay = random.uniform(
                    delay * 0.7,
                    delay,
                )

                print(f"等待 {actual_delay:.2f} 秒后重试……")
                time.sleep(actual_delay)

        raise RuntimeError("工具执行失败")

    # Circuit Breaker 包裹整个 Retry
    if breaker is not None:
        return breaker.call(retry_operation)

    return retry_operation()
