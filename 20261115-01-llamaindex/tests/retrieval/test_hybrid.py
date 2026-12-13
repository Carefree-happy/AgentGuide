
from unittest.mock import MagicMock

import pytest

from app.retrieval.hybrid import HybridRetrieval
from app.retrieval.schemas import RetrievalResult


def make_result(id: str, score: float = 0.9) -> RetrievalResult:
    return RetrievalResult(
        id=id,
        score=score,
        text=f"text-{id}",
        metadata={"source": "test.txt"},
    )


def make_hybrid(weights=None, rrf_k=60):
    dense = MagicMock()
    bm25 = MagicMock()

    dense.search.return_value = [
        make_result("A"),
        make_result("B"),
    ]

    bm25.search.return_value = [
        make_result("B"),
        make_result("C"),
    ]

    hybrid = HybridRetrieval(
        dense_retrieval=dense,
        bm25_retrieval=bm25,
        weights=weights,
        rrf_k=rrf_k,
    )

    return hybrid, dense, bm25


def test_hybrid_search():
    hybrid, dense, bm25 = make_hybrid()

    results = hybrid.search(
        query="什么是 RAG？",
        top_k=5,
    )

    dense.search.assert_called_once_with(
        query="什么是 RAG？",
        top_k=5,
    )

    bm25.search.assert_called_once_with(
        query="什么是 RAG？",
        top_k=5,
    )

    assert len(results) == 3

    # B 同时出现在两路结果中，融合后只保留一条
    assert len({result.id for result in results}) == 3

    assert results[0].id == "B"


def test_hybrid_custom_weights():
    hybrid, _, _ = make_hybrid(
        weights=[2.0, 1.0],
    )

    results = hybrid.search(
        query="RAG",
        top_k=5,
    )

    scores = {
        result.id: result.score
        for result in results
    }

    assert scores["A"] == pytest.approx(
        2 / 61
    )

    assert scores["B"] == pytest.approx(
        2 / 62 + 1 / 61
    )

    assert scores["C"] == pytest.approx(
        1 / 62
    )


def test_hybrid_empty_results():
    hybrid, dense, bm25 = make_hybrid()

    dense.search.return_value = []
    bm25.search.return_value = []

    results = hybrid.search("RAG")

    assert results == []


def test_hybrid_one_empty_result():
    hybrid, dense, bm25 = make_hybrid()

    dense.search.return_value = []
    bm25.search.return_value = [
        make_result("A"),
    ]

    results = hybrid.search("RAG")

    assert len(results) == 1
    assert results[0].id == "A"


@pytest.mark.parametrize(
    "query,top_k",
    [
        ("", 5),
        ("   ", 5),
        ("RAG", 0),
        ("RAG", -1),
    ],
)
def test_hybrid_invalid_search_arguments(query, top_k):
    hybrid, dense, bm25 = make_hybrid()

    with pytest.raises(ValueError):
        hybrid.search(
            query=query,
            top_k=top_k,
        )

    dense.search.assert_not_called()
    bm25.search.assert_not_called()


@pytest.mark.parametrize(
    "weights,rrf_k",
    [
        ([1.0], 60),
        ([1.0, 1.0, 1.0], 60),
        ([0.0, 1.0], 60),
        ([-1.0, 1.0], 60),
        (None, 0),
        (None, -1),
    ],
)
def test_hybrid_invalid_constructor_arguments(weights, rrf_k):
    with pytest.raises(ValueError):
        make_hybrid(
            weights=weights,
            rrf_k=rrf_k,
        )

# uv run pytest tests/retrieval/test_hybrid.py -v
# uv run pytest tests/retrieval/ -v