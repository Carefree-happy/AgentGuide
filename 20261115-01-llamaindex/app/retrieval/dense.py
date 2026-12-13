
import logging
from app.monitoring.decorators import monitor_time

from app.retrieval.interfaces import VectorStore
from app.retrieval.query import SimpleQuery
from app.retrieval.schemas import RetrievalResult
from app.util.client.embedClient import embedding_batch


logger = logging.getLogger(__name__)


class DenseRetrieval:
    """Dense 向量检索"""

    def __init__(
        self,
        vector_store: VectorStore,
        collection_name: str,
    ) -> None:
        if not collection_name:
            raise ValueError("collection_name 不能为空")

        self.vector_store = vector_store
        self.collection_name = collection_name

    @monitor_time(metric_path="retrieval.dense_embedding_ms")
    def _embed(self, query: str) -> list:
        """执行 Query Embedding，并单独记录耗时。"""
        return embedding_batch([query])

    @monitor_time(metric_path="retrieval.dense_search_ms")
    def _search_vector_store(
        self,
        vector: list,
        top_k: int,
    ) -> list[RetrievalResult]:
        """执行向量数据库查询，并单独记录耗时。"""
        return self.vector_store.search(
            collection_name=self.collection_name,
            vector=vector,
            top_k=top_k,
        )

    @monitor_time(
        metric_path="retrieval.dense_total_ms",
        count_path="retrieval.dense_call_count",
    )
    def search(
        self,
        query: str,
        top_k: int = 20,
    ) -> list[RetrievalResult]:
        """
        Dense 检索。

        Args:
            query: 用户查询文本
            top_k: 返回结果数量

        Returns:
            统一检索结果
        """
        if top_k <= 0:
            raise ValueError("top_k 必须大于 0")

        simple_query = SimpleQuery.from_text(query)

        logger.info(
            "开始 Dense Retrieval，collection=%s，top_k=%d",
            self.collection_name,
            top_k,
        )

        # 1. Query Embedding
        vectors = self._embed(simple_query.text)

        if len(vectors) != 1:
            raise RuntimeError(
                f"Embedding 数量异常，期望 1，实际 {len(vectors)}"
            )

        vector = vectors[0]

        if not vector:
            raise RuntimeError("Embedding 返回空向量")

        # 2. Vector Store Retrieval
        results = self._search_vector_store(vector, top_k)

        logger.info(
            "Dense Retrieval 完成，返回 %d 条结果",
            len(results),
        )

        return results
