from unittest.mock import Mock

from app.retrieval.hyde_hybrid_retrieval import HyDEHybridRetrieval
from app.retrieval.schemas import QueryResult
from app.retrieval.schemas import RetrievalResult


def test_hyde_hybrid_retrieval():
    # 1. 准备 Mock
    query_strategy = Mock()
    dense_retrieval = Mock()
    bm25_retrieval = Mock()

    query_strategy.generate.return_value = QueryResult(
        queries=("假设性文档内容",)
    )

    dense_retrieval.search.return_value = [
        RetrievalResult(
            id="1",
            score=0.9,
            text="Dense 文档",
        )
    ]

    bm25_retrieval.search.return_value = [
        RetrievalResult(
            id="2",
            score=0.8,
            text="BM25 文档",
        )
    ]

    # 2. 创建检索对象
    retrieval = HyDEHybridRetrieval(
        query_strategy=query_strategy,
        dense_retrieval=dense_retrieval,
        bm25_retrieval=bm25_retrieval,
    )

    # 3. 执行检索
    results = retrieval.search(
        query="什么是 RAG？",
        top_k=10,
    )

    # 4. 验证 HyDE 输入
    query_strategy.generate.assert_called_once_with("什么是 RAG？")

    # 5. 验证 Dense 使用假设性文档
    dense_retrieval.search.assert_called_once_with(
        query="假设性文档内容",
        top_k=10,
    )

    # 6. 验证 BM25 使用原始问题
    bm25_retrieval.search.assert_called_once_with(
        query="什么是 RAG？",
        top_k=10,
    )

    # 7. 验证融合结果
    assert len(results) == 2
    assert {result.id for result in results} == {"1", "2"}


def test_hyde_hybrid_retrieval_invalid_query():
    retrieval = HyDEHybridRetrieval(
        query_strategy=Mock(),
        dense_retrieval=Mock(),
        bm25_retrieval=Mock(),
    )

    import pytest

    with pytest.raises(ValueError):
        retrieval.search(query="   ")

    with pytest.raises(ValueError):
        retrieval.search(query="RAG", top_k=0)

# pytest tests/retrieval/test_hyde_hybrid_retrieval.py -v