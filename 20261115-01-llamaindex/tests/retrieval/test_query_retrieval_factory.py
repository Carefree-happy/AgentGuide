from unittest.mock import Mock, patch

import pytest

from app.retrieval.query_retrieval_factory import get_query_retrieval
from app.retrieval.query_retrieval import QueryRetrieval
from app.retrieval.multi_query_retrieval import MultiQueryRetrieval
from app.retrieval.hyde_retrieval import HyDERetrieval


@pytest.fixture
def mock_vector_store():
    with patch(
        "app.retrieval.query_retrieval_factory.get_vector_store"
    ) as mock_factory:
        mock_factory.return_value = Mock()
        yield mock_factory


@pytest.mark.parametrize(
    ("name", "expected_type"),
    [
        ("simple_dense", QueryRetrieval),
        ("simple_bm25", QueryRetrieval),
        ("simple_hybrid", QueryRetrieval),
        ("multi_query", MultiQueryRetrieval),
        ("hyde", HyDERetrieval),
    ],
)
def test_query_retrieval_factory(
    mock_vector_store,
    name,
    expected_type,
):
    retrieval = get_query_retrieval(
        name=name,
        collection_name="rag_docs",
    )

    assert isinstance(retrieval, expected_type)

    mock_vector_store.assert_called_once_with("qdrant")


def test_query_retrieval_factory_milvus(mock_vector_store):
    get_query_retrieval(
        name="simple_dense",
        collection_name="rag_docs",
        vector_store_name="milvus",
    )

    mock_vector_store.assert_called_once_with("milvus")


def test_query_retrieval_factory_invalid_collection():
    with pytest.raises(ValueError):
        get_query_retrieval(
            name="simple_dense",
            collection_name="",
        )


def test_query_retrieval_factory_invalid_top_k():
    with pytest.raises(ValueError):
        get_query_retrieval(
            name="simple_dense",
            collection_name="rag_docs",
            top_k=0,
        )


def test_query_retrieval_factory_invalid_strategy(mock_vector_store):
    with pytest.raises(ValueError):
        get_query_retrieval(
            name="invalid",
            collection_name="rag_docs",
        )
# uv run pytest tests/retrieval/test_query_retrieval_factory.py -v