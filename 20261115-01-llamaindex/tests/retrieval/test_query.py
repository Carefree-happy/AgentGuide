
import pytest

from app.retrieval.query import SimpleQuery


def test_simple_query():
    query = SimpleQuery.from_text("  什么是 RAG？  ")

    assert query.text == "什么是 RAG？"


def test_empty_query():
    with pytest.raises(ValueError):
        SimpleQuery.from_text("   ")


def test_invalid_query_type():
    with pytest.raises(TypeError):
        SimpleQuery.from_text(123)


def test_query_is_immutable():
    query = SimpleQuery.from_text("什么是 RAG？")

    with pytest.raises(AttributeError):
        query.text = "新的问题"

# uv run pytest tests/retrieval/test_query.py -v