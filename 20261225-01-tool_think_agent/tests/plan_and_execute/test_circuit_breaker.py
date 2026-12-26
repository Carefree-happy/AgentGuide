
import time

import pytest

from app.U import CircuitBreaker, CircuitOpenError


def get_weather():
    raise TimeoutError("天气 API 请求超时")


def test_circuit_breaker_opens_after_three_failures():

    breaker = CircuitBreaker(
        failure_threshold=3,
        recovery_timeout=1,
    )

    # 连续失败 3 次
    for _ in range(3):
        with pytest.raises(TimeoutError):
            breaker.call(get_weather)

    assert breaker.state.name == "OPEN"
    assert breaker.failure_count == 3

    # 熔断期间拒绝请求
    with pytest.raises(CircuitOpenError):
        breaker.call(get_weather)

    print("熔断器已打开，正常请求被拒绝")


def test_circuit_breaker_half_open_and_reopen():

    breaker = CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=0.1,
    )

    # 第一次失败，打开熔断器
    with pytest.raises(TimeoutError):
        breaker.call(get_weather)

    assert breaker.state.name == "OPEN"

    # 等待恢复时间
    time.sleep(0.15)

    # 半开状态进行恢复探测
    with pytest.raises(TimeoutError):
        breaker.call(get_weather)

    # 探测失败，重新打开熔断器
    assert breaker.state.name == "OPEN"

    print("恢复探测失败，熔断器重新打开")

# PYTHONPATH=. uv run python tests/plan_and_execute/test_circuit_breaker.py
