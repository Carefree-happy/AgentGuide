from app.retrieval.dense import DenseRetrieval
from app.retrieval.interfaces import QueryStrategy
from app.retrieval.schemas import RetrievalResult


class HyDERetrieval:
    """HyDE + Dense 检索"""

    def __init__(
        self,
        query_strategy: QueryStrategy,
        dense_retrieval: DenseRetrieval,
    ) -> None:
        self.query_strategy = query_strategy
        self.dense_retrieval = dense_retrieval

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

        # 1. 生成假设性文档
        query_result = self.query_strategy.generate(query)

        # 2. 使用假设性文档执行 Dense 检索
        hypothetical_document = query_result.queries[0]

        return self.dense_retrieval.search(
            query=hypothetical_document,
            top_k=top_k,
        )