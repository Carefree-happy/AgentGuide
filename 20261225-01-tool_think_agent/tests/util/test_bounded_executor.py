import threading
import pytest
from app.tools.thread_pool import ThreadPoolBusyError, BoundedThreadPoolExecutor


def test_rejects_task_when_capacity_is_full():
    executor = BoundedThreadPoolExecutor(
        max_workers=2,
        max_queue=1,
    )

    hold_event = threading.Event()
    started_event = threading.Event()

    def blocking_task():
        started_event.set()
        hold_event.wait()

    try:
        # 前两个任务占用两个工作线程
        future1 = executor.submit(blocking_task)
        future2 = executor.submit(blocking_task)

        # 确认两个线程已经开始执行
        assert started_event.wait(timeout=2)

        # 第三个任务进入等待队列
        future3 = executor.submit(lambda: "queued")

        # 第四个任务超过容量，应该被拒绝
        with pytest.raises(ThreadPoolBusyError):
            executor.submit(lambda: "rejected")

        hold_event.set()

        assert future1.result(timeout=2) is None
        assert future2.result(timeout=2) is None
        assert future3.result(timeout=2) == "queued"

    finally:
        hold_event.set()
        executor.shutdown()


def test_cancelled_queued_task_releases_capacity():
    executor = BoundedThreadPoolExecutor(
        max_workers=1,
        max_queue=1,
    )

    hold_event = threading.Event()
    started_event = threading.Event()

    def blocking_task():
        started_event.set()
        hold_event.wait()

    try:
        future1 = executor.submit(blocking_task)
        assert started_event.wait(timeout=2)

        future2 = executor.submit(lambda: "queued")

        # 第二个任务尚未开始，应该可以取消
        assert future2.cancel()

        # 取消后应该释放队列名额
        future3 = executor.submit(lambda: "new task")

        hold_event.set()

        assert future1.result(timeout=2) is None
        assert future3.result(timeout=2) == "new task"

    finally:
        hold_event.set()
        executor.shutdown()

# PYTHONPATH=. uv run pytest tests/util/test_bounded_executor.py -v -s