from unittest.mock import MagicMock

import pytest

from app.retrieval.adapters.milvus import MilvusAdapter
from app.retrieval.schemas import RetrievalResult


@pytest.fixture
def mock_client():
    return MagicMock()


@pytest.fixture
def adapter(mock_client):
    return MilvusAdapter(client=mock_client)


def test_search_success(adapter, mock_client):
    mock_client.search.return_value = [
        [
            {
                "id": "chunk-001",
                "distance": 0.92,
                "entity": {
                    "text": "RAG 是检索增强生成",
                    "source": "bin.txt",
                    "page": "1",
                    "chunk_index": 10,
                },
            }
        ]
    ]

    results = adapter.search(
        collection_name="rag_docs",
        vector=[0.1, 0.2, 0.3],
        top_k=5,
    )

    assert len(results) == 1
    assert isinstance(results[0], RetrievalResult)

    assert results[0].id == "chunk-001"
    assert results[0].score == 0.92
    assert results[0].text == "RAG 是检索增强生成"

    assert results[0].metadata == {
        "source": "bin.txt",
        "page": "1",
        "chunk_index": 10,
    }

    mock_client.search.assert_called_once()


def test_search_empty(adapter, mock_client):
    mock_client.search.return_value = [[]]

    results = adapter.search(
        collection_name="rag_docs",
        vector=[0.1, 0.2, 0.3],
    )

    assert results == []


def test_search_skip_invalid_text(adapter, mock_client):
    mock_client.search.return_value = [
        [
            {
                "id": "chunk-001",
                "distance": 0.92,
                "entity": {
                    "text": "",
                    "source": "bin.txt",
                },
            }
        ]
    ]

    results = adapter.search(
        collection_name="rag_docs",
        vector=[0.1, 0.2, 0.3],
    )

    assert results == []


@pytest.mark.parametrize(
    "kwargs",
    [
        {"collection_name": "", "vector": [0.1]},
        {"collection_name": "rag_docs", "vector": []},
        {"collection_name": "rag_docs", "vector": [0.1], "top_k": 0},
    ],
)
def test_search_invalid_arguments(adapter, mock_client, kwargs):
    with pytest.raises(ValueError):
        adapter.search(**kwargs)

    mock_client.search.assert_not_called()

def test_search_sparse_success(adapter, mock_client):
    mock_client.search.return_value = [
        [
            {
                "id": "doc-1",
                "distance": 2.5,
                "entity": {
                    "text": "Python 是一种编程语言",
                    "source": "python.txt",
                    "page": "1",
                },
            }
        ]
    ]

    results = adapter.search_sparse(
        collection_name="rag_docs",
        query="Python 编程语言",
        top_k=5,
    )

    assert len(results) == 1
    assert results[0].id == "doc-1"
    assert results[0].score == 2.5
    assert results[0].text == "Python 是一种编程语言"
    assert results[0].metadata["source"] == "python.txt"

    kwargs = mock_client.search.call_args.kwargs

    assert kwargs["anns_field"] == "bm25"
    assert kwargs["data"] == ["Python 编程语言"]
    assert kwargs["search_params"]["metric_type"] == "BM25"
# uv run pytest tests/retrieval/test_milvus_adapter.py -v