
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.retrieval.adapters.qdrant import QdrantAdapter
from app.retrieval.schemas import RetrievalResult

import pytest
from unittest.mock import MagicMock

from app.retrieval.adapters.qdrant import QdrantAdapter

@pytest.fixture
def mock_client():
    return MagicMock()


@pytest.fixture
def adapter(mock_client):
    return QdrantAdapter(client=mock_client)


def test_qdrant_search():
    client = MagicMock()

    client.query_points.return_value = SimpleNamespace(
        points=[
            SimpleNamespace(
                id="chunk-001",
                score=0.92,
                payload={
                    "text": "RAG 是检索增强生成技术",
                    "source": "rag.pdf",
                    "page": 10,
                    "chunk_index": 1,
                },
            )
        ]
    )

    adapter = QdrantAdapter(client=client)

    results = adapter.search(
        collection_name="rag_docs",
        vector=[0.1, 0.2, 0.3],
        top_k=5,
    )

    client.query_points.assert_called_once_with(
        collection_name="rag_docs",
        query=[0.1, 0.2, 0.3],
        using="dense",
        limit=5,
        with_payload=True,
        with_vectors=False,
    )

    assert len(results) == 1

    result = results[0]

    assert isinstance(result, RetrievalResult)
    assert result.id == "chunk-001"
    assert result.score == 0.92
    assert result.text == "RAG 是检索增强生成技术"
    assert result.metadata["source"] == "rag.pdf"
    assert result.metadata["page"] == 10


def test_qdrant_skip_empty_text():
    client = MagicMock()

    client.query_points.return_value = SimpleNamespace(
        points=[
            SimpleNamespace(
                id="chunk-002",
                score=0.8,
                payload={"source": "test.pdf"},
            )
        ]
    )

    adapter = QdrantAdapter(client=client)

    results = adapter.search(
        collection_name="rag_docs",
        vector=[0.1, 0.2],
    )

    assert results == []


def test_search_sparse_success(adapter, mock_client):
    from types import SimpleNamespace

    mock_client.query_points.return_value = SimpleNamespace(
        points=[
            SimpleNamespace(
                id="doc-1",
                score=0.85,
                payload={
                    "text": "Python 是一种编程语言",
                    "source": "python.txt",
                    "page": "1",
                },
            )
        ]
    )

    results = adapter.search_sparse(
        collection_name="rag_docs",
        query="Python 编程语言",
        top_k=5,
    )

    assert len(results) == 1
    assert results[0].id == "doc-1"
    assert results[0].score == 0.85
    assert results[0].text == "Python 是一种编程语言"
    assert results[0].metadata["source"] == "python.txt"

    kwargs = mock_client.query_points.call_args.kwargs

    assert kwargs["using"] == "bm25"
    assert kwargs["limit"] == 5
    assert kwargs["query"].text == "Python 编程语言"
# uv run pytest tests/retrieval/test_qdrant_adapter.py -v