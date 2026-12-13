from app.monitoring.context import reset_metrics, set_metrics
from app.monitoring.decorators import monitor_elapsed
from app.monitoring.metrics import RagMetrics


def test_monitor_elapsed_records_time():
    """验证完整函数墙钟耗时。"""

    metrics = RagMetrics()
    token = set_metrics(metrics)

    try:

        @monitor_elapsed("retrieval_total_ms")
        def mock_retrieval():
            return ["doc1", "doc2"]

        result = mock_retrieval()

        assert result == ["doc1", "doc2"]
        assert metrics.retrieval_total_ms >= 0

    finally:
        reset_metrics(token)


def test_monitor_elapsed_records_time_on_exception():
    """验证异常退出时也记录耗时。"""

    metrics = RagMetrics()
    token = set_metrics(metrics)

    try:

        @monitor_elapsed("retrieval_total_ms")
        def mock_retrieval():
            raise ValueError("检索失败")

        try:
            mock_retrieval()
        except ValueError:
            pass

        assert metrics.retrieval_total_ms >= 0

    finally:
        reset_metrics(token)


def test_monitor_result_count():
    """验证最终上下文数量统计。"""

    metrics = RagMetrics()
    token = set_metrics(metrics)

    try:

        from app.monitoring.decorators import monitor_result_count

        @monitor_result_count("context_count")
        def mock_rerank():
            return [
                {"text": "文档一"},
                {"text": "文档二"},
                {"text": "文档三"},
            ]

        result = mock_rerank()

        assert len(result) == 3
        assert metrics.context_count == 3

    finally:
        reset_metrics(token)
# uv run pytest tests/monitoring/test_elapsed_monitoring.py -v

# uv run pytest tests/monitoring/ -v