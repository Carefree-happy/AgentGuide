from unittest.mock import Mock

import pytest

from app.retrieval.query_retrieval import QueryRetrieval
from app.retrieval.schemas import QueryResult
from app.retrieval.schemas import RetrievalResult


@pytest.fixture
def retrieval():
    query_strategy = Mock()

    query_strategy.generate.return_value = QueryResult(
        queries=("什么是 RAG？",)
    )

    retrieval_strategy = Mock()

    retrieval_strategy.search.return_value = [
        RetrievalResult(
            id="1",
            score=0.9,
            text="RAG 文档",
            metadata={},
        )
    ]

    return QueryRetrieval(
        query_strategy=query_strategy,
        retrieval_strategy=retrieval_strategy,
    )


def test_query_retrieval(retrieval):
    result = retrieval.search("什么是 RAG？", top_k=5)

    assert len(result) == 1
    assert result[0].id == "1"

    retrieval.query_strategy.generate.assert_called_once_with(
        "什么是 RAG？"
    )

    retrieval.retrieval_strategy.search.assert_called_once_with(
        query="什么是 RAG？",
        top_k=5,
    )


def test_query_retrieval_rejects_multiple_queries():
    query_strategy = Mock()
    query_strategy.generate.return_value = QueryResult(
        queries=("问题一", "问题二")
    )

    retrieval = QueryRetrieval(
        query_strategy=query_strategy,
        retrieval_strategy=Mock(),
    )

    with pytest.raises(ValueError):
        retrieval.search("原始问题")


def test_query_retrieval_empty_query(retrieval):
    with pytest.raises(ValueError):
        retrieval.search("   ")


def test_query_retrieval_invalid_top_k(retrieval):
    with pytest.raises(ValueError):
        retrieval.search("什么是 RAG？", top_k=0)