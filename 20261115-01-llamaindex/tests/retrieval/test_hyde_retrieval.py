from unittest.mock import Mock

import pytest

from app.retrieval.hyde_retrieval import HyDERetrieval
from app.retrieval.schemas import QueryResult
from app.retrieval.schemas import RetrievalResult


@pytest.fixture
def retrieval():
    query_strategy = Mock()

    query_strategy.generate.return_value = QueryResult(
        queries=("RAG 是一种结合检索与生成的技术。",)
    )

    dense_retrieval = Mock()

    dense_retrieval.search.return_value = [
        RetrievalResult(
            id="1",
            score=0.95,
            text="RAG 相关文档",
            metadata={},
        )
    ]

    return HyDERetrieval(
        query_strategy=query_strategy,
        dense_retrieval=dense_retrieval,
    )


def test_hyde_retrieval(retrieval):
    result = retrieval.search("什么是 RAG？", top_k=5)

    assert len(result) == 1
    assert result[0].id == "1"

    retrieval.query_strategy.generate.assert_called_once_with(
        "什么是 RAG？"
    )

    retrieval.dense_retrieval.search.assert_called_once_with(
        query="RAG 是一种结合检索与生成的技术。",
        top_k=5,
    )


def test_hyde_retrieval_empty_query(retrieval):
    with pytest.raises(ValueError):
        retrieval.search("   ")


def test_hyde_retrieval_invalid_query_type(retrieval):
    with pytest.raises(TypeError):
        retrieval.search(123)


def test_hyde_retrieval_invalid_top_k(retrieval):
    with pytest.raises(ValueError):
        retrieval.search("什么是 RAG？", top_k=0)

# uv run pytest tests/retrieval/test_hyde_retrieval.py -v