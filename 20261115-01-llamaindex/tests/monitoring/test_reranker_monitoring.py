from app.monitoring.context import reset_metrics, set_metrics
from app.monitoring.metrics import RagMetrics
from app.util.strategy import reranker


def test_reranker_monitoring(monkeypatch):
    """验证 Reranker 输入、输出数量和预测耗时。"""

    metrics = RagMetrics()
    token = set_metrics(metrics)

    class FakeModel:
        def predict(self, pairs):
            return [0.9, 0.8, 0.7]

    monkeypatch.setattr(
        reranker,
        "_reranker",
        FakeModel(),
    )

    context_items = [
        {"text": "文档一"},
        {"text": "文档二"},
        {"text": "文档三"},
    ]

    try:
        results = reranker.rerank_context(
            question="测试问题",
            context_items=context_items,
            top_n=2,
        )

        assert len(results) == 2
        assert metrics.reranker.input_count == 3
        assert metrics.reranker.output_count == 2
        assert metrics.reranker.reranker_predict_ms >= 0

    finally:
        reset_metrics(token)

# uv run pytest tests/monitoring/test_reranker_monitoring.py -v

# uv run pytest tests/monitoring/ -v