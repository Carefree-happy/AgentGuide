from app.monitoring.decorators import monitor_retry_count
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from openai import RateLimitError


def get_retry_after(exc) -> float | None:
    """读取服务端建议的等待时间。"""

    response = getattr(exc, "response", None)

    if response is None:
        return None

    headers = response.headers

    # 优先读取毫秒格式
    retry_ms = headers.get("retry-after-ms")
    if retry_ms:
        try:
            return max(0, float(retry_ms) / 1000)
        except ValueError:
            pass

    retry_after = headers.get("Retry-After")

    if not retry_after:
        return None

    # Retry-After 可以是秒数，也可以是 HTTP 日期
    try:
        return max(0, float(retry_after))
    except ValueError:
        try:
            retry_time = parsedate_to_datetime(retry_after)

            if retry_time.tzinfo is None:
                retry_time = retry_time.replace(tzinfo=timezone.utc)

            return max(
                0,
                (retry_time - datetime.now(timezone.utc)).total_seconds()
            )
        except (TypeError, ValueError, OverflowError):
            return None


@monitor_retry_count()
def call_with_retry(
    func,
    *args,
    max_retries=5,
    base_delay=1,
    max_delay=30,
    on_retry=None,
    **kwargs
):
    """指数退避 + Full Jitter + 服务端 Retry-After。"""

    for attempt in range(max_retries + 1):
        print(f"🚀 开始请求，第 {attempt + 1} 次")

        try:
            return func(*args, **kwargs)

        except RateLimitError as exc:

            if attempt >= max_retries:
                print(f"❌ 429 重试次数耗尽：{max_retries}")
                raise

            # 优先遵守服务端建议
            server_delay = get_retry_after(exc)

            if server_delay is not None:
                wait_time = server_delay
                reason = "服务端 Retry-After"
            else:
                # 指数退避 + Full Jitter
                upper_bound = min(
                    max_delay,
                    base_delay * (4 ** attempt)
                )

                wait_time = random.uniform(0, upper_bound)
                reason = "指数退避 + Full Jitter"

            print(
                f"⚠️ 429，第 {attempt + 1} 次重试，"
                f"等待 {wait_time:.2f}s，策略：{reason}"
            )

            if on_retry is not None:
                on_retry()
            time.sleep(wait_time)
