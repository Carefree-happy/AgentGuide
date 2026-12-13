import pytest

from app.retrieval.query_strategies.simple import SimpleQueryStrategy
from app.retrieval.schemas import QueryResult


def test_simple_query_strategy():
    strategy = SimpleQueryStrategy()

    result = strategy.generate("  什么是 RAG？  ")

    assert isinstance(result, QueryResult)
    assert result.queries == ("什么是 RAG？",)


def test_simple_query_strategy_empty_query():
    strategy = SimpleQueryStrategy()

    with pytest.raises(ValueError):
        strategy.generate("   ")


def test_simple_query_strategy_invalid_query_type():
    strategy = SimpleQueryStrategy()

    with pytest.raises(TypeError):
        strategy.generate(123)

# uv run pytest tests/retrieval/test_simple_query_strategy.py -v