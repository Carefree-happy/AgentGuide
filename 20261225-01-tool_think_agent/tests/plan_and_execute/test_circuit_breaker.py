
import time

from app.U import CircuitBreaker


def get_weather():
    raise TimeoutError("天气 API 请求超时")


def test_circuit_breaker():

    breaker = CircuitBreaker(
        failure_threshold=3,
        recovery_timeout=3,
    )

    # 连续失败 3 次，触发熔断
    for i in range(3):
        try:
            breaker.call(get_weather)
        except TimeoutError as e:
            print(f"第 {i + 1} 次失败：{e}")

    # 熔断期间，直接拒绝请求
    try:
        breaker.call(get_weather)
    except RuntimeError as e:
        print(f"熔断保护：{e}")

    # 等待恢复时间
    print("等待 3 秒……")
    time.sleep(3)

    # 半开状态，尝试恢复
    try:
        breaker.call(get_weather)
    except TimeoutError as e:
        print(f"恢复探测失败：{e}")


test_circuit_breaker()

# PYTHONPATH=. uv run python tests/plan_and_execute/test_circuit_breaker.py
