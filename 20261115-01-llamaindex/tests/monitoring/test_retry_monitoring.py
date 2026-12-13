from unittest.mock import Mock

import pytest
from openai import RateLimitError

from app.monitoring.context import reset_metrics, set_metrics
from app.monitoring.decorators import monitor_retry_count
from app.monitoring.metrics import RagMetrics

from app.util.agents.llm_retry import call_with_retry
import app.util.agents.llm_retry as retry_module


@pytest.fixture
def metrics():
    """创建独立的请求监控上下文。"""
    rag_metrics = RagMetrics()
    token = set_metrics(rag_metrics)

    yield rag_metrics

    reset_metrics(token)


def test_monitor_retry_count_without_retry(metrics):
    """验证没有重试时，记录 0。"""

    @monitor_retry_count()
    def mock_call(on_retry=None):
        return "success"

    assert mock_call() == "success"

    assert metrics.llm.call_count == 1
    assert metrics.llm.retry_count == 0
    assert metrics.llm.retry_counts == [0]


def test_monitor_retry_count_multiple_calls(metrics):
    """验证多次调用分别记录重试次数。"""

    retry_results = [0, 0, 0]

    @monitor_retry_count()
    def mock_call(retry_times, on_retry=None):
        for _ in range(retry_times):
            on_retry()

        return "success"

    for retry_times in retry_results:
        mock_call(retry_times)

    assert metrics.llm.call_count == 3
    assert metrics.llm.retry_count == 0
    assert metrics.llm.retry_counts == [0, 0, 0]


def test_monitor_retry_count_hyde_scenario(metrics):
    """验证 HyDE 两次 LLM 调用分别重试 3 次和 2 次。"""

    @monitor_retry_count()
    def mock_call(retry_times, on_retry=None):
        for _ in range(retry_times):
            on_retry()

        return "success"

    mock_call(3)
    mock_call(2)

    assert metrics.llm.call_count == 2
    assert metrics.llm.retry_count == 5
    assert metrics.llm.retry_counts == [3, 2]


def test_monitor_retry_count_preserves_original_callback(metrics):
    """验证原始 on_retry 回调仍然执行。"""

    callback = Mock()

    @monitor_retry_count()
    def mock_call(on_retry=None):
        on_retry()
        return "success"

    mock_call(on_retry=callback)

    callback.assert_called_once()
    assert metrics.llm.retry_count == 1
    assert metrics.llm.retry_counts == [1]


def test_monitor_retry_count_without_context():
    """验证没有监控上下文时不影响原函数。"""

    @monitor_retry_count()
    def mock_call(on_retry=None):
        return "success"

    assert mock_call() == "success"


def test_call_with_retry_records_actual_retries(metrics, monkeypatch):
    """验证真实 429 重试次数能够被监控。"""

    monkeypatch.setattr(retry_module.time, "sleep", lambda _: None)

    attempts = 0

    def mock_llm():
        nonlocal attempts
        attempts += 1

        if attempts <= 2:
            raise RateLimitError(
                message="rate limit",
                response=Mock(headers={}),
                body=None,
            )

        return "success"

    result = call_with_retry(
        mock_llm,
        max_retries=5,
    )

    assert result == "success"
    assert attempts == 3

    assert metrics.llm.call_count == 1
    assert metrics.llm.retry_count == 2
    assert metrics.llm.retry_counts == [2]


def test_call_with_retry_records_actual_retries(metrics, monkeypatch):
    """验证真实 429 重试次数能够被监控。"""

    monkeypatch.setattr(retry_module.time, "sleep", lambda _: None)

    attempts = 0

    def mock_llm():
        nonlocal attempts
        attempts += 1

        if attempts <= 2:
            raise RateLimitError(
                message="rate limit",
                response=Mock(headers={}),
                body=None,
            )

        return "success"

    result = call_with_retry(
        mock_llm,
        max_retries=5,
    )

    assert result == "success"
    assert attempts == 3

    assert metrics.llm.call_count == 1
    assert metrics.llm.retry_count == 2
    assert metrics.llm.retry_counts == [2]


from app.util.agents import agent


def test_answer_generation_monitoring(metrics, monkeypatch):
    """验证最终回答 LLM 耗时监控。"""

    def mock_call_with_retry(func, prompt, **kwargs):
        return "测试回答"

    monkeypatch.setattr(
        agent,
        "call_with_retry",
        mock_call_with_retry,
    )

    result = agent._generate_answer("测试问题")

    assert result == "测试回答"
    assert metrics.llm.answer_generation_ms >= 0

# uv run pytest tests/monitoring/test_retry_monitoring.py -v
# uv run pytest tests/monitoring/ -v