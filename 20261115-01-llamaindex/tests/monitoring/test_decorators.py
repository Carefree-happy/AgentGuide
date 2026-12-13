
import time

import pytest

from app.monitoring.context import (
    get_metrics,
    reset_metrics,
    set_metrics,
)
from app.monitoring.decorators import monitor_time
from app.monitoring.metrics import RagMetrics


@pytest.fixture
def metrics():
    """创建独立的请求监控上下文。"""
    rag_metrics = RagMetrics()
    token = set_metrics(rag_metrics)

    yield rag_metrics

    reset_metrics(token)


def test_monitor_time_records_elapsed(metrics):
    """验证装饰器能够记录函数执行耗时。"""

    @monitor_time(
        metric_path="retrieval.dense_embedding_ms",
        count_path="retrieval.dense_call_count",
    )
    def mock_embedding():
        time.sleep(0.02)
        return [0.1, 0.2]

    result = mock_embedding()

    assert result == [0.1, 0.2]
    assert metrics.retrieval.dense_embedding_ms > 0
    assert metrics.retrieval.dense_call_count == 1


def test_monitor_time_accumulates_metrics(metrics):
    """验证多次调用时，指标采用累加方式。"""

    @monitor_time(
        metric_path="retrieval.bm25_search_ms",
        count_path="retrieval.bm25_call_count",
    )
    def mock_search():
        time.sleep(0.01)

    mock_search()
    mock_search()
    mock_search()

    assert metrics.retrieval.bm25_search_ms > 0
    assert metrics.retrieval.bm25_call_count == 3


def test_monitor_time_records_when_exception(metrics):
    """验证函数异常时也会记录耗时和调用次数。"""

    @monitor_time(
        metric_path="retrieval.rrf_fusion_ms",
        count_path="retrieval.rrf_call_count",
    )
    def mock_fusion():
        time.sleep(0.01)
        raise ValueError("测试异常")

    with pytest.raises(ValueError, match="测试异常"):
        mock_fusion()

    assert metrics.retrieval.rrf_fusion_ms > 0
    assert metrics.retrieval.rrf_call_count == 1


def test_monitor_time_without_context():
    """验证没有监控上下文时，原函数仍然正常执行。"""

    assert get_metrics() is None

    @monitor_time(
        metric_path="retrieval.dense_search_ms",
        count_path="retrieval.dense_call_count",
    )
    def mock_search():
        return "success"

    assert mock_search() == "success"


def test_monitor_time_preserves_function_metadata(metrics):
    """验证装饰器保留原函数名称和文档。"""

    @monitor_time("retrieval.dense_search_ms")
    def mock_search():
        """测试函数文档。"""
        return "success"

    assert mock_search.__name__ == "mock_search"
    assert mock_search.__doc__ == "测试函数文档。"

def test_monitor_time_counts_result_items(metrics):
    """验证装饰器根据返回值 queries 属性统计数量。"""

    from app.retrieval.schemas import QueryResult

    @monitor_time(
        metric_path="query.query_rewrite_ms",
        result_count_path="query.query_count",
    )
    def mock_generate():
        return QueryResult(queries=("问题一", "问题二", "问题三"))

    mock_generate()

    assert metrics.query.query_count == 3
# uv run pytest tests/monitoring/test_decorators.py -v
# uv run pytest tests/monitoring/ -v