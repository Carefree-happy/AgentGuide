from app.retrieval.hybrid import HybridRetrieval
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.interfaces import QueryStrategy
from app.retrieval.schemas import RetrievalResult


class MultiQueryRetrieval:
    """多查询混合检索"""

    def __init__(
        self,
        query_strategy: QueryStrategy,
        hybrid_retrieval: HybridRetrieval,
        rrf_k: int = 60,
    ) -> None:

        if rrf_k <= 0:
            raise ValueError("rrf_k 必须大于 0")

        self.query_strategy = query_strategy
        self.hybrid_retrieval = hybrid_retrieval
        self.rrf_k = rrf_k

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

        # 1. 生成多个查询
        query_result = self.query_strategy.generate(query)

        # 2. 每个查询独立执行 Hybrid Retrieval
        result_lists = [
            self.hybrid_retrieval.search(
                query=generated_query,
                top_k=top_k,
            )
            for generated_query in query_result.queries
        ]

        # 3. 对多组检索结果执行全局 RRF
        return reciprocal_rank_fusion(
            result_lists=result_lists,
            top_k=top_k,
            k=self.rrf_k,
        )