from app.retrieval.dense import DenseRetrieval
from app.retrieval.bm25 import BM25Retrieval
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.interfaces import QueryStrategy
from app.retrieval.schemas import RetrievalResult


class HyDEHybridRetrieval:
    """HyDE + Hybrid 检索"""

    def __init__(
        self,
        query_strategy: QueryStrategy,
        dense_retrieval: DenseRetrieval,
        bm25_retrieval: BM25Retrieval,
        rrf_k: int = 60,
    ) -> None:
        if rrf_k <= 0:
            raise ValueError("rrf_k 必须大于 0")

        self.query_strategy = query_strategy
        self.dense_retrieval = dense_retrieval
        self.bm25_retrieval = bm25_retrieval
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

        # 1. 使用原始问题生成 HyDE 假设性文档
        query_result = self.query_strategy.generate(query)
        hypothetical_document = query_result.queries[0]

        # 2. Dense 使用 HyDE 文档
        dense_results = self.dense_retrieval.search(
            query=hypothetical_document,
            top_k=top_k,
        )

        # 3. BM25 使用原始问题
        bm25_results = self.bm25_retrieval.search(
            query=query.strip(),
            top_k=top_k,
        )

        # 4. RRF 融合
        return reciprocal_rank_fusion(
            result_lists=[dense_results, bm25_results],
            top_k=top_k,
            k=self.rrf_k,
        )