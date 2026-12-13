
from app.retrieval.dense import DenseRetrieval
from app.retrieval.bm25 import BM25Retrieval
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.schemas import RetrievalResult


class HybridRetrieval:
    """Dense + BM25 混合检索"""

    def __init__(
        self,
        dense_retrieval: DenseRetrieval,
        bm25_retrieval: BM25Retrieval,
        weights: list[float] | None = None,
        rrf_k: int = 60,
    ) -> None:

        if rrf_k <= 0:
            raise ValueError("rrf_k 必须大于 0")

        if weights is not None:
            if len(weights) != 2:
                raise ValueError("weights 必须包含两个权重")

            if any(weight <= 0 for weight in weights):
                raise ValueError("weights 必须全部大于 0")

        self.dense_retrieval = dense_retrieval
        self.bm25_retrieval = bm25_retrieval
        self.weights = weights
        self.rrf_k = rrf_k

    def search(
        self,
        query: str,
        top_k: int = 20,
    ) -> list[RetrievalResult]:

        if not query or not query.strip():
            raise ValueError("query 不能为空")

        if top_k <= 0:
            raise ValueError("top_k 必须大于 0")

        # 1. Dense Retrieval
        dense_results = self.dense_retrieval.search(
            query=query,
            top_k=top_k,
        )

        # 2. BM25 Retrieval
        bm25_results = self.bm25_retrieval.search(
            query=query,
            top_k=top_k,
        )

        # 3. RRF Fusion
        return reciprocal_rank_fusion(
            result_lists=[
                dense_results,
                bm25_results,
            ],
            top_k=top_k,
            k=self.rrf_k,
            weights=self.weights,
        )
