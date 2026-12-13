import pytest

from app.retrieval.factory import get_vector_store
from app.retrieval.adapters.qdrant import QdrantAdapter
from app.retrieval.adapters.milvus import MilvusAdapter


def test_get_qdrant_store():
    store = get_vector_store("qdrant")
    assert isinstance(store, QdrantAdapter)


def test_get_milvus_store():
    store = get_vector_store("milvus")
    assert isinstance(store, MilvusAdapter)


def test_get_unsupported_store():
    with pytest.raises(ValueError):
        get_vector_store("unsupported")

# uv run pytest tests/retrieval/ -v