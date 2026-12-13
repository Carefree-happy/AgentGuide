from typing import Literal

from app.retrieval.factory import get_vector_store
from app.retrieval.dense import DenseRetrieval
from app.retrieval.bm25 import BM25Retrieval
from app.retrieval.hybrid import HybridRetrieval
from app.retrieval.multi_query_retrieval import MultiQueryRetrieval
from app.retrieval.hyde_retrieval import HyDERetrieval
from app.retrieval.query_retrieval import QueryRetrieval
from app.retrieval.query_strategies.simple import SimpleQueryStrategy
from app.retrieval.query_strategies.multi_query import MultiQueryStrategy
from app.retrieval.query_strategies.hyde import HyDEStrategy
from app.retrieval.hyde_hybrid_retrieval import HyDEHybridRetrieval


QueryRetrievalType = Literal[
    "simple_dense",
    "simple_bm25",
    "simple_hybrid",
    "multi_query",
    "hyde",
    "hyde_hybrid",
]


def get_query_retrieval(
    name: QueryRetrievalType,
    collection_name: str,
    vector_store_name: Literal["qdrant", "milvus"] = "qdrant",
    top_k: int = 20,
):
    if not collection_name:
        raise ValueError("collection_name 不能为空")

    if top_k <= 0:
        raise ValueError("top_k 必须大于 0")

    vector_store = get_vector_store(vector_store_name)

    dense = DenseRetrieval(
        vector_store=vector_store,
        collection_name=collection_name,
    )

    bm25 = BM25Retrieval(
        vector_store=vector_store,
        collection_name=collection_name,
    )

    if name == "simple_dense":
        return QueryRetrieval(
            query_strategy=SimpleQueryStrategy(),
            retrieval_strategy=dense,
        )

    if name == "simple_bm25":
        return QueryRetrieval(
            query_strategy=SimpleQueryStrategy(),
            retrieval_strategy=bm25,
        )

    if name == "simple_hybrid":
        hybrid = HybridRetrieval(
            dense_retrieval=dense,
            bm25_retrieval=bm25,
        )

        return QueryRetrieval(
            query_strategy=SimpleQueryStrategy(),
            retrieval_strategy=hybrid,
        )

    if name == "multi_query":
        hybrid = HybridRetrieval(
            dense_retrieval=dense,
            bm25_retrieval=bm25,
        )

        return MultiQueryRetrieval(
            query_strategy=MultiQueryStrategy(),
            hybrid_retrieval=hybrid,
        )

    if name == "hyde":
        return HyDERetrieval(
            query_strategy=HyDEStrategy(),
            dense_retrieval=dense,
        )

    if name == "hyde_hybrid":
        return HyDEHybridRetrieval(
            query_strategy=HyDEStrategy(),
            dense_retrieval=dense,
            bm25_retrieval=bm25,
        )

    raise ValueError(f"不支持的查询检索策略: {name}")