from unittest.mock import patch

from app.retrieval.schemas import RetrievalResult
from app.retrieval.vector_retrieval import bm25_search


@patch("app.retrieval.vector_retrieval.BM25Retrieval")
def test_bm25_search(mock_retrieval):
    mock_retrieval.return_value.search.return_value = [
        RetrievalResult(
            id="doc-1",
            score=2.5,
            text="Python 是一种编程语言",
            metadata={"source": "python.txt"},
        )
    ]

    results = bm25_search(
        collection_name="rag_docs",
        query="Python",
        top_k=5,
    )

    assert len(results) == 1
    assert results[0]["_id"] == "doc-1"
    assert results[0]["_score"] == 2.5
    assert results[0]["text"] == "Python 是一种编程语言"
    assert results[0]["source"] == "python.txt"

# uv run pytest tests/retrieval/ -v