from app.retrieval.interfaces import QueryStrategy
from app.retrieval.schemas import QueryResult


class FakeQueryStrategy:
    def generate(self, query: str) -> QueryResult:
        return QueryResult(queries=(query,))


def test_query_strategy_protocol():
    strategy = FakeQueryStrategy()

    assert isinstance(strategy, QueryStrategy)
    assert strategy.generate("什么是 RAG？").queries == ("什么是 RAG？",)

# uv run pytest tests/retrieval/test_query_interfaces.py -v