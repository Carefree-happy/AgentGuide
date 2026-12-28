
import threading
import time

from semaphore import Semaphore

# 编译 C++ 动态库
# bash cpp/experiments/semaphore/build.sh

# 运行 Python 测试
# PYTHONPATH=. uv run python cpp/experiments/semaphore/test_semaphore.py

def test_basic():
    print("\n========== 基础测试 ==========")

    sem = Semaphore(initial=2, maximum=2)

    print("初始许可:", sem.available)

    assert sem.try_acquire()
    assert sem.try_acquire()

    print("获取两个许可:", sem.available)

    # 没有许可，非阻塞获取失败
    assert not sem.try_acquire()

    # 超时获取
    start = time.monotonic()

    result = sem.acquire_for(500)

    elapsed = time.monotonic() - start

    print("超时获取结果:", result)
    print("等待时间:", round(elapsed, 2), "秒")

    assert not result

    # 释放许可
    sem.release()

    assert sem.available == 1

    print("释放一个许可:", sem.available)

    # 重新获取
    assert sem.try_acquire()

    print("重新获取成功:", sem.available)

    sem.release()
    sem.release()

    assert sem.available == 2

    sem.close()

    print("基础测试通过")


def test_blocking_wakeup():
    print("\n========== 阻塞唤醒测试 ==========")

    sem = Semaphore(initial=0, maximum=1)

    def worker():
        print("工作线程：等待许可...")

        sem.acquire()

        print("工作线程：获得许可，开始执行")

        time.sleep(0.5)

        print("工作线程：执行完毕")

        sem.release()

    t = threading.Thread(target=worker)

    t.start()

    time.sleep(1)

    print("主线程：释放许可")

    sem.release()

    t.join()

    print("最终许可数量:", sem.available)

    sem.close()

    print("阻塞唤醒测试通过")


def test_concurrency():
    print("\n========== 并发容量测试 ==========")

    max_workers = 3
    thread_count = 10
    iterations = 10

    sem = Semaphore(
        initial=max_workers,
        maximum=max_workers,
    )

    inside = 0
    max_inside = 0

    counter = 0

    # 保护 Python 测试统计数据
    stats_lock = threading.Lock()

    def worker():
        nonlocal inside, max_inside, counter

        for _ in range(iterations):

            sem.acquire()

            try:
                with stats_lock:
                    inside += 1
                    max_inside = max(max_inside, inside)

                # 模拟实际业务
                time.sleep(0.02)

                with stats_lock:
                    counter += 1

            finally:
                with stats_lock:
                    inside -= 1

                sem.release()

    threads = [
        threading.Thread(target=worker)
        for _ in range(thread_count)
    ]

    for t in threads:
        t.start()

    for t in threads:
        t.join()

    print("预期任务数:", thread_count * iterations)
    print("实际任务数:", counter)
    print("最大同时执行数:", max_inside)
    print("最大允许执行数:", max_workers)
    print("剩余许可:", sem.available)

    assert counter == thread_count * iterations
    assert max_inside <= max_workers
    assert sem.available == max_workers

    sem.close()

    print("并发容量测试通过")


if __name__ == "__main__":
    test_basic()
    test_blocking_wakeup()
    test_concurrency()

    print("\n全部测试通过！")


