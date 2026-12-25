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

    def call(self, func, *args, **kwargs):

        # OPEN 状态：检查是否可以尝试恢复
        if self.state == CircuitState.OPEN:

            elapsed = time.monotonic() - self.last_failure_time

            if elapsed < self.recovery_timeout:
                raise CircuitOpenError("Circuit Breaker 已熔断，拒绝请求")

            self.state = CircuitState.HALF_OPEN
            print("熔断器进入 HALF_OPEN，尝试恢复……")

        try:
            result = func(*args, **kwargs)

        except Exception:
            self.failure_count += 1
            self.last_failure_time = time.monotonic()

            if (
                self.state == CircuitState.HALF_OPEN
                or self.failure_count >= self.failure_threshold
            ):
                self.state = CircuitState.OPEN
                print("熔断器打开，暂停请求")

            raise

        else:
            self.failure_count = 0
            self.state = CircuitState.CLOSED
            print("请求成功，熔断器关闭")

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

