from typing import Literal

from app.retrieval.interfaces import VectorStore
from app.retrieval.adapters.qdrant import QdrantAdapter
from app.retrieval.adapters.milvus import MilvusAdapter


VectorStoreType = Literal["qdrant", "milvus"]


def get_vector_store(
    name: VectorStoreType = "qdrant",
) -> VectorStore:

    if name == "qdrant":
        return QdrantAdapter()

    if name == "milvus":
        return MilvusAdapter()

    raise ValueError(f"不支持的向量数据库: {name}")