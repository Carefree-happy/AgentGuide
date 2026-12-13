
from typing import Protocol

from app.retrieval.schemas import RetrievalResult


class VectorStore(Protocol):
    """向量数据库统一检索接口"""

    def search(
        self,
        collection_name: str,
        vector: list[float],
        top_k: int = 20,
    ) -> list[RetrievalResult]:
        """根据向量检索相似 Chunk"""
        ...

    def search_sparse(
        self,
        collection_name: str,
        query: str,
        top_k: int = 20,
    ) -> list[RetrievalResult]:
        """BM25 稀疏检索"""
        ...

from typing import Protocol, runtime_checkable

from app.retrieval.schemas import QueryResult

@runtime_checkable
class QueryStrategy(Protocol):
    """查询生成策略统一接口"""

    def generate(self, query: str) -> QueryResult:
        ...
