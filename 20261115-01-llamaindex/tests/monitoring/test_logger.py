import json
import logging

from app.monitoring.logger import log_metrics
from app.monitoring.metrics import RagMetrics


def test_log_metrics(caplog):
    """验证监控指标能够输出为完整 JSON。"""

    metrics = RagMetrics(
        query_strategy="multi_query",
        retrieval_strategy="hybrid",
        vector_store="qdrant",
        context_count=5,
        total_ms=3500.0,
    )

    metrics.llm.call_count = 3
    metrics.llm.retry_count = 2
    metrics.llm.retry_counts = [0, 1, 1]

    with caplog.at_level(logging.INFO, logger="rag.monitoring"):
        log_metrics(metrics)

    assert len(caplog.records) == 1

    data = json.loads(caplog.records[0].message)

    assert data["status"] == "success"
    assert data["query_strategy"] == "multi_query"
    assert data["retrieval_strategy"] == "hybrid"
    assert data["context_count"] == 5
    assert data["llm"]["call_count"] == 3
    assert data["llm"]["retry_count"] == 2
    assert data["llm"]["retry_counts"] == [0, 1, 1]


def test_log_metrics_failed_status(caplog):
    """验证异常请求状态能够写入日志。"""

    metrics = RagMetrics()

    with caplog.at_level(logging.INFO, logger="rag.monitoring"):
        log_metrics(metrics, status="error")

    data = json.loads(caplog.records[0].message)

    assert data["status"] == "error"

# uv run pytest tests/monitoring/test_logger.py -v