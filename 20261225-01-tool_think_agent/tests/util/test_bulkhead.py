import threading

import pytest
from app.tools.thread_pool import _EXECUTORS, ThreadPoolBusyError, get_tool_executor
from app.U import invoke_with_timeout


class FakeTool:
    def __init__(self, name):
        self.name = name

    def invoke(self, args):
        return f"{self.name} success"


def test_tools_use_independent_executors():
    """不同类型的工具应该使用独立线程池。"""

    memory = FakeTool("search_personal_memory")
    weather = FakeTool("get_weather")
    database = FakeTool("query_database")

    assert get_tool_executor(memory) is not get_tool_executor(weather)
    assert get_tool_executor(memory) is not get_tool_executor(database)
    assert get_tool_executor(weather) is not get_tool_executor(database)


def test_memory_saturation_does_not_affect_http():
    """Memory 线程池满载时，HTTP 线程池仍然可以执行任务。"""

    memory_executor = _EXECUTORS["memory"]

    release_event = threading.Event()
    all_started = threading.Event()
    lock = threading.Lock()
    started_count = 0

    def blocking_task():
        nonlocal started_count

        with lock:
            started_count += 1
            if started_count == 5:
                all_started.set()

        release_event.wait()

    futures = []

    try:
        # 占满 Memory 的 5 个工作线程
        for _ in range(5):
            futures.append(memory_executor.submit(blocking_task))

        assert all_started.wait(timeout=3)

        # Memory 已经满载，但 HTTP 应该不受影响
        weather = FakeTool("get_weather")
        result = invoke_with_timeout(weather, {}, timeout=3)

        assert result == "get_weather success"

    finally:
        release_event.set()

        for future in futures:
            future.result(timeout=3)


def test_memory_pool_rejects_excess_tasks():
    """Memory 线程池超过最大容量后，应该拒绝新任务。"""

    memory_executor = _EXECUTORS["memory"]

    release_event = threading.Event()
    started_count = 0
    started_lock = threading.Lock()
    all_started = threading.Event()

    def blocking_task():
        nonlocal started_count

        with started_lock:
            started_count += 1
            if started_count == 5:
                all_started.set()

        release_event.wait()

    futures = []

    try:
        # 5 个执行中 + 10 个排队中 = 15 个任务
        for _ in range(15):
            futures.append(memory_executor.submit(blocking_task))

        assert all_started.wait(timeout=3)

        # 第 16 个任务应该被拒绝
        with pytest.raises(ThreadPoolBusyError):
            memory_executor.submit(blocking_task)

    finally:
        release_event.set()

        for future in futures:
            future.result(timeout=3)

# PYTHONPATH=. uv run pytest tests/util/test_bulkhead.py -v -s
