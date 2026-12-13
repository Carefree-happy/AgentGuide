
import pytest

from app.monitoring.context import reset_metrics, set_metrics
from app.monitoring.metrics import RagMetrics
from app.retrieval.query_strategies.multi_query import MultiQueryStrategy
from app.retrieval.query_strategies.hyde import HyDEStrategy
from app.retrieval.query_strategies.simple import SimpleQueryStrategy


@pytest.fixture
def metrics():
    rag_metrics = RagMetrics()
    token = set_metrics(rag_metrics)

    from app.monitoring.context import get_metrics
    assert get_metrics() is rag_metrics 

    yield rag_metrics

    reset_metrics(token)


def test_multi_query_monitoring(metrics, monkeypatch):
    """验证 Multi-Query 改写耗时和 Query 数量。"""
    from app.monitoring.context import get_metrics
    import app.retrieval.query_strategies.multi_query as module

    monkeypatch.setattr(
        module,
        "call_with_retry",
        lambda *args, **kwargs: "查询方向一\n查询方向二",
    )

    strategy = MultiQueryStrategy(num_queries=2)

    assert get_metrics() is metrics

    result = strategy.generate("原始问题")

    assert len(result.queries) == 3
    assert result.queries[0] == "原始问题"

    assert metrics.query.query_rewrite_ms >= 0
    assert metrics.query.query_count == 3

    assert metrics.llm.query_rewrite_llm_ms >= 0


def test_hyde_monitoring(metrics, monkeypatch):
    """验证 HyDE 改写耗时和假设文档数量。"""

    import app.retrieval.query_strategies.hyde as module

    monkeypatch.setattr(
        module,
        "call_with_retry",
        lambda *args, **kwargs: "这是生成的假设性文档。",
    )

    strategy = HyDEStrategy()

    result = strategy.generate("原始问题")

    assert len(result.queries) == 1

    assert metrics.query.query_rewrite_ms >= 0
    assert metrics.query.query_count == 1

    assert metrics.llm.query_rewrite_llm_ms >= 0


def test_simple_query_monitoring(metrics):
    """验证 Simple Query 不调用 LLM，但记录 Query 数量。"""

    strategy = SimpleQueryStrategy()

    result = strategy.generate("  原始问题  ")

    assert result.queries == ("原始问题",)

    assert metrics.query.query_rewrite_ms >= 0
    assert metrics.query.query_count == 1

    assert metrics.llm.query_rewrite_llm_ms == 0


def test_query_count_accumulates(metrics, monkeypatch):
    """验证多个 Query Strategy 调用时，Query 数量累计。"""

    import app.retrieval.query_strategies.hyde as module

    monkeypatch.setattr(
        module,
        "call_with_retry",
        lambda *args, **kwargs: "假设性文档",
    )

    strategy = HyDEStrategy()

    strategy.generate("问题一")
    strategy.generate("问题二")

    assert metrics.query.query_count == 2

# uv run pytest tests/monitoring/test_query_strategy_monitoring.py -v