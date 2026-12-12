from app.util.client.qdrantClient import qdrant_client
from app.util.utils.commom import format_points_output

from app.util.strategy._engine import VectorStore

class QdrantStore(VectorStore):

    def search(
        self,
        vector,
        collection_name,
        top_k=3,
        **kwargs
    ):
        res = qdrant_client.query_points(
            collection_name=collection_name,
            query=vector,
            using=kwargs.pop("using", "dense"),
            limit=top_k,
            with_payload=kwargs.pop("with_payload", True),
            **kwargs,
        )

        return format_points_output(res)

    def search_native(self, **kwargs):
        """Qdrant 原生检索接口"""

        res = qdrant_client.query_points(**kwargs)

        return format_points_output(res)

    def upsert(self, collection_name, data, **kwargs):
        return qdrant_client.upsert(
            collection_name=collection_name,
            points=data,
            **kwargs,
        )

    def delete(self, collection_name, ids, **kwargs):
        return qdrant_client.delete(
            collection_name=collection_name,
            points_selector=ids,
            **kwargs,
        )


def search_by_vector(
    vector,
    collection_name,
    top_k=3
):
    res = qdrant_client.query_points(
        collection_name,
        query=vector,
        using="dense",
        limit=top_k,
        with_payload=True,
    )

    return format_points_output(res)

def search_by_qdrant(**kwargs):

    res = qdrant_client.query_points(**kwargs)

    return format_points_output(res)