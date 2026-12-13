import logging
from typing import Any

from pymilvus import MilvusClient

from app.retrieval.schemas import RetrievalResult
from app.util.config.settings import settings

logger = logging.getLogger(__name__)

milvus_client = MilvusClient(
    uri=settings.MILVUS_CLIENT_URL,
    token=settings.MILVUS_CLIENT_TOKEN
)

class MilvusAdapter:
    """Milvus 向量数据库检索适配器"""

    OUTPUT_FIELDS = [
        "text",
        "_key",
        "doc_md5",
        "chunk_index",
        "chunk_version",
        "embedding_model_version",
        "source",
        "page",
    ]

    def __init__(
        self,
        client: MilvusClient | None = None,
    ) -> None:
        self.client = client if client is not None else milvus_client

    def search(
        self,
        collection_name: str,
        vector: list[float],
        top_k: int = 20,
    ) -> list[RetrievalResult]:

        if not collection_name:
            raise ValueError("collection_name 不能为空")

        if not vector:
            raise ValueError("vector 不能为空")

        if top_k <= 0:
            raise ValueError("top_k 必须大于 0")

        try:
            response = self.client.search(
                collection_name=collection_name,
                data=[vector],
                anns_field="dense",
                search_params={
                    "metric_type": "COSINE",
                    "params": {
                        "ef": 64,
                    },
                },
                limit=top_k,
                output_fields=self.OUTPUT_FIELDS,
            )

            results: list[RetrievalResult] = []

            # 单条查询，取第一组结果
            hits = response[0] if response else []

            for hit in hits:
                entity: dict[str, Any] = hit.get("entity") or {}

                text = entity.get("text")

                if not isinstance(text, str) or not text.strip():
                    logger.warning(
                        "跳过缺少有效 text 的 Milvus Entity: id=%s",
                        hit.get("id"),
                    )
                    continue

                metadata = {
                    key: value
                    for key, value in entity.items()
                    if key != "text"
                }

                results.append(
                    RetrievalResult(
                        id=str(hit["id"]),
                        score=float(hit["distance"]),
                        text=text,
                        metadata=metadata,
                    )
                )

            logger.info(
                "Milvus Dense 检索完成: collection=%s, top_k=%d, results=%d",
                collection_name,
                top_k,
                len(results),
            )

            return results

        except Exception:
            logger.exception(
                "Milvus Dense 检索失败: collection=%s",
                collection_name,
            )
            raise

    def search_sparse(
        self,
        collection_name: str,
        query: str,
        top_k: int = 20,
    ) -> list[RetrievalResult]:
        """执行 Milvus BM25 检索"""

        if not collection_name:
            raise ValueError("collection_name 不能为空")

        if not query or not query.strip():
            raise ValueError("query 不能为空")

        if top_k <= 0:
            raise ValueError("top_k 必须大于 0")

        try:
            response = self.client.search(
                collection_name=collection_name,
                data=[query],
                anns_field="bm25",
                search_params={
                    "metric_type": "BM25",
                    "params": {},
                },
                limit=top_k,
                output_fields=self.OUTPUT_FIELDS,
            )

            results: list[RetrievalResult] = []
            hits = response[0] if response else []

            for hit in hits:
                entity: dict[str, Any] = hit.get("entity") or {}
                text = entity.get("text")

                if not isinstance(text, str) or not text.strip():
                    logger.warning(
                        "跳过缺少有效 text 的 Milvus Entity: id=%s",
                        hit.get("id"),
                    )
                    continue

                metadata = {
                    key: value
                    for key, value in entity.items()
                    if key != "text"
                }

                results.append(
                    RetrievalResult(
                        id=str(hit["id"]),
                        score=float(hit["distance"]),
                        text=text,
                        metadata=metadata,
                    )
                )

            logger.info(
                "Milvus BM25 检索完成: collection=%s, top_k=%d, results=%d",
                collection_name,
                top_k,
                len(results),
            )

            return results

        except Exception:
            logger.exception(
                "Milvus BM25 检索失败: collection=%s",
                collection_name,
            )
            raise