from types import SimpleNamespace

import pytest

from app.monitoring.context import reset_metrics, set_metrics
from app.monitoring.metrics import RagMetrics
from app.retrieval.dense import DenseRetrieval
from app.retrieval.bm25 import BM25Retrieval
from app.retrieval.fusion import reciprocal_rank_fusion


@pytest.fixture
def metrics():
    rag_metrics = RagMetrics()
    token = set_metrics(rag_metrics)

    yield rag_metrics

    reset_metrics(token)


class FakeVectorStore:
    """模拟向量数据库。"""

    def search(self, **kwargs):
        return []

    def search_sparse(self, **kwargs):
        return []


def test_dense_monitoring(metrics, monkeypatch):
    """验证 Dense 的各阶段监控指标。"""

    import app.retrieval.dense as dense_module

    monkeypatch.setattr(
        dense_module,
        "embedding_batch",
        lambda texts: [[0.1, 0.2, 0.3]],
    )

    retrieval = DenseRetrieval(
        vector_store=FakeVectorStore(),
        collection_name="test_collection",
    )

    result = retrieval.search("测试问题", top_k=5)

    assert result == []
    assert metrics.retrieval.dense_embedding_ms >= 0
    assert metrics.retrieval.dense_search_ms >= 0
    assert metrics.retrieval.dense_total_ms >= 0
    assert metrics.retrieval.dense_call_count == 1


def test_bm25_monitoring(metrics):
    """验证 BM25 的监控指标。"""

    retrieval = BM25Retrieval(
        vector_store=FakeVectorStore(),
        collection_name="test_collection",
    )

    result = retrieval.search("测试问题", top_k=5)

    assert result == []
    assert metrics.retrieval.bm25_search_ms >= 0
    assert metrics.retrieval.bm25_total_ms >= 0
    assert metrics.retrieval.bm25_call_count == 1


def test_rrf_monitoring(metrics):
    """验证 RRF 的监控指标。"""

    result_a = SimpleNamespace(
        id="doc-1",
        score=0.9,
        text="文档一",
        metadata={},
    )

    result_b = SimpleNamespace(
        id="doc-2",
        score=0.8,
        text="文档二",
        metadata={},
    )

    results = reciprocal_rank_fusion(
        result_lists=[[result_a, result_b]],
        top_k=2,
    )

    assert len(results) == 2
    assert metrics.retrieval.rrf_fusion_ms >= 0
    assert metrics.retrieval.rrf_call_count == 1

# uv run pytest tests/monitoring/test_retrieval_monitoring.py -v
# uv run pytest tests/retrieval/ tests/monitoring/ -v