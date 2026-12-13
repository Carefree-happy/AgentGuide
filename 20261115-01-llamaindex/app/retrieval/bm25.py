from app.retrieval.interfaces import VectorStore
from app.retrieval.schemas import RetrievalResult


class BM25Retrieval:
    """统一 BM25 检索"""

    def __init__(
        self,
        vector_store: VectorStore,
        collection_name: str,
    ) -> None:
        self.vector_store = vector_store
        self.collection_name = collection_name

    def search(
        self,
        query: str,
        top_k: int = 20,
    ) -> list[RetrievalResult]:

        if not query or not query.strip():
            raise ValueError("query 不能为空")

        if top_k <= 0:
            raise ValueError("top_k 必须大于 0")

        return self.vector_store.search_sparse(
            collection_name=self.collection_name,
            query=query,
            top_k=top_k,
        )