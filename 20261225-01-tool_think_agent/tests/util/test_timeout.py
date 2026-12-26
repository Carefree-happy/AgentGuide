
import time

from app.U import invoke_with_timeout


def slow_api():
    print("天气 API 开始执行……")

    time.sleep(5)

    print("天气 API 执行完成")

    return "晴天，温度 30℃"


def test_timeout():

    start = time.monotonic()

    try:
        result = invoke_with_timeout(
            slow_api,
            {},
            timeout=2,
        )

        print(f"执行成功：{result}")

    except TimeoutError as e:
        print(f"执行失败：{e}")

    elapsed = time.monotonic() - start

    print(f"调用方等待时间：{elapsed:.2f} 秒")


test_timeout()

# PYTHONPATH=. uv run python tests/util/test_timeout.py
