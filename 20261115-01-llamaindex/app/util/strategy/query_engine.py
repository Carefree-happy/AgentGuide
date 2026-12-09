from app.util.client.qdrantClient import qdrant_client
from app.util.utils.commom import format_points_output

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