
from app.monitoring.decorators import monitor_time
from app.retrieval.query import SimpleQuery
from app.retrieval.interfaces import QueryStrategy
from app.retrieval.schemas import QueryResult


class SimpleQueryStrategy:
    """简单查询策略：直接使用用户原始问题"""

    @monitor_time(
        metric_path="query.query_rewrite_ms",
        result_count_path="query.query_count",
    )
    def generate(self, query: str) -> QueryResult:
        simple_query = SimpleQuery.from_text(query)

        return QueryResult(
            queries=(simple_query.text,)
        )