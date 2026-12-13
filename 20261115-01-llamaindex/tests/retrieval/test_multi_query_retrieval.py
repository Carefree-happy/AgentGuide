from unittest.mock import Mock

import pytest

from app.retrieval.multi_query_retrieval import MultiQueryRetrieval
from app.retrieval.schemas import QueryResult
from app.retrieval.schemas import RetrievalResult


@pytest.fixture
def retrieval():
    query_strategy = Mock()

    query_strategy.generate.return_value = QueryResult(
        queries=(
            "什么是 RAG？",
            "RAG 如何进行向量检索？",
            "RAG 如何结合知识库？",
        )
    )

    hybrid_retrieval = Mock()

    hybrid_retrieval.search.side_effect = [
        [
            RetrievalResult(
                id="1",
                score=0.9,
                text="文档 A",
                metadata={},
            ),
            RetrievalResult(
                id="2",
                score=0.8,
                text="文档 B",
                metadata={},
            ),
        ],
        [
            RetrievalResult(
                id="2",
                score=0.9,
                text="文档 B",
                metadata={},
            ),
            RetrievalResult(
                id="3",
                score=0.8,
                text="文档 C",
                metadata={},
            ),
        ],
        [
            RetrievalResult(
                id="1",
                score=0.9,
                text="文档 A",
                metadata={},
            ),
        ],
    ]

    return MultiQueryRetrieval(
        query_strategy=query_strategy,
        hybrid_retrieval=hybrid_retrieval,
    )


def test_multi_query_retrieval(retrieval):
    result = retrieval.search(
        query="什么是 RAG？",
        top_k=2,
    )

    assert len(result) == 2

    assert result[0].id == "1"
    assert result[1].id == "2"

    assert all(isinstance(item, RetrievalResult) for item in result)

    retrieval.query_strategy.generate.assert_called_once_with(
        "什么是 RAG？"
    )

    assert retrieval.hybrid_retrieval.search.call_count == 3


def test_multi_query_retrieval_invalid_query(retrieval):
    with pytest.raises(ValueError):
        retrieval.search("   ")


def test_multi_query_retrieval_invalid_top_k(retrieval):
    with pytest.raises(ValueError):
        retrieval.search("什么是 RAG？", top_k=0)


def test_multi_query_retrieval_invalid_rrf_k():
    with pytest.raises(ValueError):
        MultiQueryRetrieval(
            query_strategy=Mock(),
            hybrid_retrieval=Mock(),
            rrf_k=0,
        )

# uv run pytest tests/retrieval/test_multi_query_retrieval.py -v