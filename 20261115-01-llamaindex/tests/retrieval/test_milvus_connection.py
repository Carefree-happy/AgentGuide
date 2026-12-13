from app.util.strategy.milvus_engine import milvus_client
from app.util.config.settings import settings


def test_milvus_collection_info():
    collection_name = settings.MILVUS_CLIENT_COLLECTION_NAME

    assert milvus_client.has_collection(
        collection_name=collection_name
    )

    schema = milvus_client.describe_collection(
        collection_name=collection_name
    )

    print("\nCollection Schema:")
    print(schema)

    load_state = milvus_client.get_load_state(
        collection_name=collection_name
    )

    print("\nLoad State:")
    print(load_state)


from app.retrieval.adapters.milvus import MilvusAdapter
from app.util.client.embedClient import embedding_batch

def test_milvus_dense_search():
    query = settings.QUESTION

    vector = embedding_batch([query])[0]

    adapter = MilvusAdapter()

    results = adapter.search(
        collection_name=settings.MILVUS_CLIENT_COLLECTION_NAME,
        vector=vector,
        top_k=5,
    )

    print("\n检索结果：")
    for item in results:
        print({
            "id": item.id,
            "score": item.score,
            "text": item.text[:100],
            "metadata": item.metadata,
        })

#     assert isinstance(results, list)


from app.retrieval.dense import DenseRetrieval
def test_milvus_dense_retrieval():
    retrieval = DenseRetrieval(
        vector_store=MilvusAdapter(),
        collection_name=settings.MILVUS_CLIENT_COLLECTION_NAME,
    )

    results = retrieval.search(
        query=settings.QUESTION,
        top_k=5,
    )

    for item in results:
        print({
            "id": item.id,
            "score": item.score,
            "text": item.text[:30],
        })

    assert isinstance(results, list)

# uv run pytest tests/retrieval/test_milvus_connection.py -v -s