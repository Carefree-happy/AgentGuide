from unittest.mock import MagicMock

import pytest

from app.retrieval.bm25 import BM25Retrieval
from app.retrieval.schemas import RetrievalResult


def test_bm25_retrieval():
    vector_store = MagicMock()

    vector_store.search_sparse.return_value = [
        RetrievalResult(
            id="doc-1",
            score=2.5,
            text="Python 是一种编程语言",
            metadata={"source": "python.txt"},
        )
    ]

    retrieval = BM25Retrieval(
        vector_store=vector_store,
        collection_name="rag_docs",
    )

    results = retrieval.search(
        query="Python 编程语言",
        top_k=5,
    )

    assert len(results) == 1
    assert results[0].id == "doc-1"

    vector_store.search_sparse.assert_called_once_with(
        collection_name="rag_docs",
        query="Python 编程语言",
        top_k=5,
    )


@pytest.mark.parametrize(
    "query,top_k",
    [
        ("", 5),
        ("   ", 5),
        ("Python", 0),
        ("Python", -1),
    ],
)
def test_bm25_invalid_arguments(query, top_k):
    retrieval = BM25Retrieval(
        vector_store=MagicMock(),
        collection_name="rag_docs",
    )

    with pytest.raises(ValueError):
        retrieval.search(query=query, top_k=top_k)

# uv run pytest tests/retrieval/test_bm25.py -v