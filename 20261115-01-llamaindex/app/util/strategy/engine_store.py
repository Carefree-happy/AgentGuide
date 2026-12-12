from typing import Protocol, Any, Literal, Optional
from app.util.strategy.qdrant_engine import QdrantStore
from app.util.strategy.milvus_engine import MilvusStore

RagStrategy = Literal["qdrant"]

class VectorStore(Protocol):  
    def search(self, **kwargs: Any) -> list: ...
    def search_native(self, query: str, top_k: int = 3, **kwargs: Any) -> list: ...

def get_vector_store(name=Optional[RagStrategy]) -> VectorStore:

    stores = {
        "qdrant": QdrantStore,
        # "milvus": MilvusStore,
    }

    store_class = stores.get(name)

    if store_class is None:
        raise ValueError(f"不支持的向量数据库: {name}")

    return store_class()

vector_store = get_vector_store("qdrant")