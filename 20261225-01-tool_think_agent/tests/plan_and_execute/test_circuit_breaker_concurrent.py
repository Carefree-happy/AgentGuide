
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from app.U import (CircuitBreaker, CircuitOpenError,)


def test_concurrent_half_open():

    breaker = CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=2,
    )

    # 先让熔断器进入 OPEN
    def failing_api():
        raise TimeoutError("API 请求失败")

    try:
        breaker.call(failing_api)
    except TimeoutError:
        print("主请求失败，熔断器已打开")

    # 等待恢复时间
    time.sleep(2.1)

    probe_started = threading.Event()
    release_probe = threading.Event()

    # 模拟一个耗时的恢复探测请求
    def slow_api():
        probe_started.set()
        release_probe.wait()
        return "API 恢复成功"

    with ThreadPoolExecutor(max_workers=2) as executor:

        # 第一个线程获得恢复探测资格
        future = executor.submit(breaker.call, slow_api)

        probe_started.wait()

        # 第二个线程不能同时进行恢复探测
        try:
            breaker.call(slow_api)
        except CircuitOpenError as e:
            print(f"第二个请求被拒绝：{e}")

        # 释放第一个线程
        release_probe.set()

        print(f"第一个请求结果：{future.result()}")

    print(f"最终熔断器状态：{breaker.state.value}")


test_concurrent_half_open()

# PYTHONPATH=. uv run tests/plan_and_execute/test_circuit_breaker_concurrent.py -v
