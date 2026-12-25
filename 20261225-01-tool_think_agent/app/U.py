
import time
import random

def invoke_with_retry(
    tool,
    args: dict,
    max_retries: int = 3,
    base_delay: float = 1,
    max_delay: float = 8,
) -> str:

    for attempt in range(1, max_retries + 1):
        try:
            return tool.invoke(args)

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
