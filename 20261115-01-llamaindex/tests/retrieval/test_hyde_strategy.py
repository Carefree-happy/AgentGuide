from unittest.mock import patch

import pytest

from app.retrieval.schemas import QueryResult
from app.retrieval.query_strategies.hyde import HyDEStrategy


def test_hyde_strategy():
    strategy = HyDEStrategy()

    with patch(
        "app.retrieval.query_strategies.hyde.call_with_retry"
    ) as mock_retry:
        mock_retry.return_value = (
            "RAG 是一种结合信息检索与大语言模型的技术。"
        )

        result = strategy.generate("什么是 RAG？")

    assert isinstance(result, QueryResult)
    assert len(result.queries) == 1
    assert "RAG" in result.queries[0]

    mock_retry.assert_called_once()


def test_hyde_strategy_empty_query():
    strategy = HyDEStrategy()

    with pytest.raises(ValueError):
        strategy.generate("   ")


def test_hyde_strategy_invalid_query_type():
    strategy = HyDEStrategy()

    with pytest.raises(TypeError):
        strategy.generate(123)


def test_hyde_strategy_empty_response():
    strategy = HyDEStrategy()

    with patch(
        "app.retrieval.query_strategies.hyde.call_with_retry"
    ) as mock_retry:
        mock_retry.return_value = "   "

        with pytest.raises(ValueError):
            strategy.generate("什么是 RAG？")

# uv run pytest tests/retrieval/test_hyde_strategy.py -v