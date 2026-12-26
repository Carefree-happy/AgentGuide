
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError


# 共享线程池，避免每次调用都创建新的线程池
_executor = ThreadPoolExecutor(max_workers=10)


def invoke_with_timeout(
    tool,
    args: dict,
    timeout: float = 3,
):
    # 兼容 LangChain Tool 和普通 Python 函数
    if hasattr(tool, "invoke"):
        future = _executor.submit(tool.invoke, args)
    else:
        future = _executor.submit(tool, **args)

    try:
        return future.result(timeout=timeout)

    except FutureTimeoutError:
        # 尝试取消任务
        future.cancel()

        raise TimeoutError(
            f"工具执行超过 {timeout} 秒，触发超时"
        )

import threading
import time
from enum import Enum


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

        except Exception:

            with self._lock:

                if is_probe:
                    # 恢复探测失败，重新熔断
                    self.state = CircuitState.OPEN
                    self.last_failure_time = time.monotonic()

                    print("恢复探测失败，重新打开熔断器")

                elif self.state == CircuitState.CLOSED:

                    self.failure_count += 1

                    if self.failure_count >= self.failure_threshold:
                        self.state = CircuitState.OPEN
                        self.last_failure_time = time.monotonic()
                        print("熔断器打开，暂停请求")

            raise

        else:

            with self._lock:

                if is_probe and self.state == CircuitState.HALF_OPEN:
                    # 恢复探测成功
                    self.state = CircuitState.CLOSED
                    self.failure_count = 0
                    self.last_failure_time = None

                    print("恢复探测成功，熔断器关闭")

                elif self.state == CircuitState.CLOSED:
                    self.failure_count = 0

            return result


import time
import random

def invoke_with_retry(
    tool,
    args: dict,
    max_retries: int = 3,
    base_delay: float = 1,
    max_delay: float = 8,
    breaker: CircuitBreaker | None = None,
) -> str:

    for attempt in range(1, max_retries + 1):
        try:
            if breaker is not None:
                return breaker.call(tool.invoke, args)

            return tool.invoke(args)

        except CircuitOpenError:
            print("熔断器已打开，停止重试。")
            raise

        except Exception as e:
            print(
                f"第 {attempt} 次执行失败："
                f"{type(e).__name__}: {e}"
            )

            if attempt == max_retries:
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

            print(f"等待 {actual_delay} 秒后重试……")
            time.sleep(actual_delay)

    raise RuntimeError("工具执行失败")

