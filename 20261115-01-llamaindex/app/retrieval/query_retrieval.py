from app.retrieval.interfaces import QueryStrategy
from app.retrieval.schemas import RetrievalResult


class QueryRetrieval:
    """Query Strategy + Retrieval Strategy 组合"""

    def __init__(
        self,
        query_strategy: QueryStrategy,
        retrieval_strategy,
    ) -> None:
        self.query_strategy = query_strategy
        self.retrieval_strategy = retrieval_strategy

    def search(
        self,
        query: str,
        top_k: int = 20,
    ) -> list[RetrievalResult]:

        if not isinstance(query, str):
            raise TypeError("query 必须是字符串")

        if not query.strip():
            raise ValueError("query 不能为空")

        if top_k <= 0:
            raise ValueError("top_k 必须大于 0")

        query_result = self.query_strategy.generate(query)

        # SimpleQuery 只有一个查询
        if len(query_result.queries) != 1:
            raise ValueError(
                "QueryRetrieval 只支持单查询策略，"
                "Multi-Query 请使用 MultiQueryRetrieval"
            )

        return self.retrieval_strategy.search(
            query=query_result.queries[0],
            top_k=top_k,
        )