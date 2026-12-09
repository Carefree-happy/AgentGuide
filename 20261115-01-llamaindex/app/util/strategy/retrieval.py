from qdrant_client import models

from app.util.client.qdrantClient import qdrant_client
from app.util.client.embedClient import embedding_batch
from app.util.strategy.query_engine import search_by_qdrant
from app.util.utils.commom import format_points_output

"""
def bm25_search
    ...
def dense_search
    ...
def hybrid_search
    ...
"""
def dense_search(query: str, collection_name: str, top_k: int = 20):
    """
    Dense 检索: 基于语义的检索   
    """
    vec = embedding_batch([query])[0]
    search_config = {
        "collection_name": collection_name,
        "query": vec,
        "using": "dense",
        "limit": top_k,
        "with_payload": True,
    }
    return search_by_qdrant(**search_config)


def bm25_search(query: str, collection_name: str, top_k: int = 20):
    """
    BM25 检索: 基于关键词的检索
        如果关键词是一个文档中没有的句子，则无法检索到该文档
    """
    search_config = {
        "collection_name": collection_name,
        "query": models.Document(
            text=query,
            model="Qdrant/bm25"
        ),
        "using": "bm25",
        "limit":top_k,
        "with_payload": True,
    }
        
    return search_by_qdrant(**search_config)


def hybrid_search(
    dense_query: str,
    sparse_query: str,
    collection_name: str,
    top_k: int = 20
):
    """
    Hybrid 检索: 基于语义和关键词的检索
    """
    dense_vec = embedding_batch([dense_query])[0]

    search_config = {
        "collection_name": collection_name,
        "query": models.FusionQuery(
            fusion=models.Fusion.RRF,
        ),

        "prefetch": [
            # 语义检索
            models.Prefetch(
                query=dense_vec,
                using="dense",
                limit=30
            ),

            # BM25 关键词检索
            models.Prefetch(
                query=models.Document(
                    text=sparse_query,
                    model="Qdrant/bm25"
                ),
                using="bm25",
                limit=30
            )
        ],
        # 融合两路结果
        "query": models.FusionQuery(
            fusion=models.Fusion.RRF
        ),
        "limit": top_k,
        "with_payload": True
    }

    return search_by_qdrant(**search_config)
