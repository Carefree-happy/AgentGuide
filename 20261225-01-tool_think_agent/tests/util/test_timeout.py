import threading
import time

import pytest

from app.U import invoke_with_timeout
from app.tools.thread_pool import TOOL_EXECUTOR_GROUPS

def test_timeout_does_not_stop_background_thread(monkeypatch):
    """调用方超时后，底层任务仍然可以继续执行。"""

    task_finished = threading.Event()

    def slow_api():
        print("天气 API 开始执行……")

        time.sleep(3)

        print("天气 API 执行完成")
        task_finished.set()

        return "晴天，温度 30℃"

    # 为普通函数指定工具名称
    slow_api.name = "test_slow_api"

    # 注册到 HTTP 线程池
    monkeypatch.setitem(
        TOOL_EXECUTOR_GROUPS,
        "test_slow_api",
        "http",
    )

    start = time.monotonic()

    with pytest.raises(TimeoutError):
        invoke_with_timeout(
            slow_api,
            {},
            timeout=1,
        )

    elapsed = time.monotonic() - start

    print(f"调用方等待时间：{elapsed:.2f} 秒")

    # 调用方应该在超时时间附近返回
    assert elapsed < 2

    # 底层任务此时还没有完成
    assert not task_finished.is_set()

    # 等待后台任务自然完成
    assert task_finished.wait(timeout=4)

    assert task_finished.is_set()

# PYTHONPATH=. uv run pytest tests/util/test_timeout.py
