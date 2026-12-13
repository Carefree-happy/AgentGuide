
from app.monitoring.metrics import (
    RagMetrics,
    QueryMetrics,
    RetrievalMetrics,
    RerankerMetrics,
    LLMMetrics,
)


def test_rag_metrics_default_values():
    """测试完整监控对象默认值。"""

    metrics = RagMetrics()

    assert metrics.query_strategy == "simple"
    assert metrics.retrieval_strategy == "dense"
    assert metrics.vector_store == "qdrant"

    assert metrics.query.query_rewrite_ms == 0.0
    assert metrics.retrieval.dense_total_ms == 0.0
    assert metrics.reranker.reranker_predict_ms == 0.0
    assert metrics.llm.answer_generation_ms == 0.0

    assert metrics.total_ms == 0.0


def test_rag_metrics_independent_instances():
    """测试不同请求的指标对象互不影响。"""

    metrics1 = RagMetrics()
    metrics2 = RagMetrics()

    metrics1.retrieval.dense_total_ms = 100

    assert metrics1.retrieval.dense_total_ms == 100
    assert metrics2.retrieval.dense_total_ms == 0


def test_retrieval_metrics_accumulation():
    """测试多次检索耗时累计。"""

    metrics = RetrievalMetrics()

    for _ in range(3):
        metrics.dense_call_count += 1
        metrics.dense_embedding_ms += 10
        metrics.dense_search_ms += 20
        metrics.dense_total_ms += 30

    assert metrics.dense_call_count == 3
    assert metrics.dense_embedding_ms == 30
    assert metrics.dense_search_ms == 60
    assert metrics.dense_total_ms == 90


def test_query_metrics():
    metrics = QueryMetrics(
        query_rewrite_ms=120,
        query_count=3,
        query_strategy="multi_query",
    )

    assert metrics.query_rewrite_ms == 120
    assert metrics.query_count == 3
    assert metrics.query_strategy == "multi_query"


def test_reranker_metrics():
    metrics = RerankerMetrics(
        reranker_load_ms=100,
        reranker_predict_ms=50,
        input_count=20,
        output_count=5,
    )

    assert metrics.reranker_load_ms == 100
    assert metrics.reranker_predict_ms == 50
    assert metrics.input_count == 20
    assert metrics.output_count == 5


def test_llm_metrics():
    metrics = LLMMetrics(
        query_rewrite_llm_ms=200,
        answer_generation_ms=500,
        retry_count=2,
    )

    assert metrics.query_rewrite_llm_ms == 200
    assert metrics.answer_generation_ms == 500
    assert metrics.retry_count == 2

# uv run pytest tests/monitoring/ -v