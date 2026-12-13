
import time

import pytest

from app.monitoring.timer import Timer


def test_timer_measure_elapsed_time():
    """测试正常计时。"""
    timer = Timer()

    timer.start()
    time.sleep(0.05)

    elapsed = timer.stop()

    assert elapsed >= 50
    assert timer.elapsed_ms >= 50


def test_timer_stop_without_start():
    """测试未启动时停止计时。"""
    timer = Timer()

    with pytest.raises(RuntimeError, match="计时器尚未启动"):
        timer.stop()


def test_timer_elapsed_without_start():
    """测试未启动时读取耗时。"""
    timer = Timer()

    with pytest.raises(RuntimeError, match="计时器尚未启动"):
        _ = timer.elapsed_ms


def test_timer_stop_multiple_times():
    """测试重复停止不会重新计算耗时。"""
    timer = Timer()

    timer.start()
    time.sleep(0.05)

    first_elapsed = timer.stop()

    time.sleep(0.05)

    second_elapsed = timer.stop()

    assert first_elapsed == second_elapsed


def test_timer_restart():
    """测试计时器重新启动。"""
    timer = Timer()

    timer.start()
    time.sleep(0.05)
    timer.stop()

    timer.start()
    time.sleep(0.05)

    elapsed = timer.stop()

    assert elapsed >= 50

# uv run pytest tests/monitoring/test_timer.py -v