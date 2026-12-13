from app.retrieval.dense import DenseRetrieval
from app.retrieval.bm25 import BM25Retrieval
from app.retrieval.hybrid import HybridRetrieval
from app.retrieval.factory import get_vector_store


# 初始化检索实例
vector_store = get_vector_store("qdrant")

def dense_search(
    collection_name: str,
    query: str,
    top_k: int = 20,
):
    """
    Dense 检索：基于语义的检索
    """

    retrieval = DenseRetrieval(
        vector_store=vector_store,
        collection_name=collection_name,
    )

    results = retrieval.search(
        query=query,
        top_k=top_k,
    )

    # 兼容原有 Reranker 和 Context Builder 的字典结构
    return [
        {
            **result.metadata,
            "text": result.text,
            "_score": result.score,
            "_id": result.id,
        }
        for result in results
    ]

def bm25_search(collection_name: str, query: str, top_k: int = 20):
    retrieval = BM25Retrieval(
        vector_store=vector_store,
        collection_name=collection_name,
    )

    results = retrieval.search(query=query, top_k=top_k)

    return [
        {
            **result.metadata,
            "text": result.text,
            "_score": result.score,
            "_id": result.id,
        }
        for result in results
    ]


def hybrid_search(
    collection_name: str,
    query: str,
    top_k: int = 20,
    weights: list[float] | None = None,
    rrf_k: int = 60,
):
    """
    Hybrid 检索：Dense + BM25 + RRF
    """

    dense_retrieval = DenseRetrieval(
        vector_store=vector_store,
        collection_name=collection_name,
    )

    bm25_retrieval = BM25Retrieval(
        vector_store=vector_store,
        collection_name=collection_name,
    )

    retrieval = HybridRetrieval(
        dense_retrieval=dense_retrieval,
        bm25_retrieval=bm25_retrieval,
        weights=weights,
        rrf_k=rrf_k,
    )

    results = retrieval.search(
        query=query,
        top_k=top_k,
    )

    return [
        {
            **result.metadata,
            "text": result.text,
            "_score": result.score,
            "_id": result.id,
        }
        for result in results
    ]
