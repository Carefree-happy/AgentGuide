from unittest.mock import patch

import pytest

from app.retrieval.query_strategies.multi_query import MultiQueryStrategy
from app.retrieval.schemas import QueryResult


def test_multi_query_strategy():
    strategy = MultiQueryStrategy(num_queries=3)

    with patch(
        "app.retrieval.query_strategies.multi_query.call_with_retry"
    ) as mock_retry:
        mock_retry.return_value = (
            "什么是 RAG？\n"
            "RAG 如何进行向量检索？\n"
            "RAG 如何结合知识库生成答案？"
        )

        result = strategy.generate("什么是 RAG？")

    assert isinstance(result, QueryResult)
    assert len(result.queries) == 3
    assert result.queries[0] == "什么是 RAG？"
    mock_retry.assert_called_once()


def test_multi_query_strategy_invalid_num_queries():
    with pytest.raises(ValueError):
        MultiQueryStrategy(num_queries=0)


def test_multi_query_strategy_empty_query():
    strategy = MultiQueryStrategy()

    with pytest.raises(ValueError):
        strategy.generate("   ")


def test_multi_query_strategy_invalid_query_type():
    strategy = MultiQueryStrategy()

    with pytest.raises(TypeError):
        strategy.generate(123)

def test_multi_query_removes_duplicates():
    strategy = MultiQueryStrategy(num_queries=3)

    with patch(
        "app.retrieval.query_strategies.multi_query.call_with_retry"
    ) as mock_retry:
        mock_retry.return_value = (
            "什么是 RAG？\n"
            "什么是 RAG？\n"
            "RAG 如何进行向量检索？"
        )

        result = strategy.generate("什么是 RAG？")

    assert len(result.queries) == 2
    assert len(set(result.queries)) == 2


def test_multi_query_preserves_original_query():
    strategy = MultiQueryStrategy(num_queries=3)

    with patch(
        "app.retrieval.query_strategies.multi_query.call_with_retry"
    ) as mock_retry:
        mock_retry.return_value = (
            "RAG 的工作原理\n"
            "RAG 的应用场景"
        )

        result = strategy.generate("什么是 RAG？")

    assert result.queries[0] == "什么是 RAG？"
# uv run pytest tests/retrieval/test_multi_query_strategy.py -v