
import logging
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client import models
from app.retrieval.schemas import RetrievalResult


logger = logging.getLogger(__name__)

qdrant_client = QdrantClient(url="localhost", grpc_port=6333)

class QdrantAdapter:
    """Qdrant 向量数据库适配器"""

    def __init__(self, client: QdrantClient | None = None) -> None:
        # 复用现有 Qdrant Client，不重复创建连接
        self.client = client if client is not None else qdrant_client

    def search(
        self,
        collection_name: str,
        vector: list[float],
        top_k: int = 20,
    ) -> list[RetrievalResult]:
        """执行 Dense 检索并转换为统一结果结构"""

        if not collection_name:
            raise ValueError("collection_name 不能为空")

        if not vector:
            raise ValueError("vector 不能为空")

        if top_k <= 0:
            raise ValueError("top_k 必须大于 0")

        try:
            response = self.client.query_points(
                collection_name=collection_name,
                query=vector,
                using="dense",
                limit=top_k,
                with_payload=True,
                with_vectors=False,
            )

            results: list[RetrievalResult] = []

            for point in response.points:
                payload: dict[str, Any] = point.payload or {}

                # 没有正文的记录不能交给后续 Context Builder
                text = payload.get("text")

                if not isinstance(text, str) or not text.strip():
                    logger.warning(
                        "跳过缺少有效 text 的 Qdrant Point: id=%s",
                        point.id,
                    )
                    continue

                metadata = {
                    key: value
                    for key, value in payload.items()
                    if key != "text"
                }

                results.append(
                    RetrievalResult(
                        id=str(point.id),
                        score=float(point.score),
                        text=text,
                        metadata=metadata,
                    )
                )

            logger.info(
                "Qdrant Dense 检索完成: collection=%s, "
                "requested=%d, returned=%d",
                collection_name,
                top_k,
                len(results),
            )

            return results

        except Exception:
            logger.exception(
                "Qdrant Dense 检索失败: collection=%s",
                collection_name,
            )
            raise

    def search_sparse(
        self,
        collection_name: str,
        query: str,
        top_k: int = 20,
    ) -> list[RetrievalResult]:
        """执行 Qdrant BM25 检索"""

        if not collection_name:
            raise ValueError("collection_name 不能为空")

        if not query or not query.strip():
            raise ValueError("query 不能为空")

        if top_k <= 0:
            raise ValueError("top_k 必须大于 0")

        try:
            response = self.client.query_points(
                collection_name=collection_name,
                query=models.Document(
                    text=query,
                    model="Qdrant/bm25",
                ),
                using="bm25",
                limit=top_k,
                with_payload=True,
                with_vectors=False,
            )

            results: list[RetrievalResult] = []

            for point in response.points:
                payload: dict[str, Any] = point.payload or {}
                text = payload.get("text")

                if not isinstance(text, str) or not text.strip():
                    logger.warning(
                        "跳过缺少有效 text 的 Qdrant Point: id=%s",
                        point.id,
                    )
                    continue

                metadata = {
                    key: value
                    for key, value in payload.items()
                    if key != "text"
                }

                results.append(
                    RetrievalResult(
                        id=str(point.id),
                        score=float(point.score),
                        text=text,
                        metadata=metadata,
                    )
                )

            logger.info(
                "Qdrant BM25 检索完成: collection=%s, top_k=%d, results=%d",
                collection_name,
                top_k,
                len(results),
            )

            return results

        except Exception:
            logger.exception(
                "Qdrant BM25 检索失败: collection=%s",
                collection_name,
            )
            raise