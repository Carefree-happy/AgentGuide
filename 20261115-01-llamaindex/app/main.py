
from app.retrieval.query_retrieval_factory import get_query_retrieval
from app.util.config.settings import settings

def run_pymilvus():

    # 1. 连接 Milvus
    retrieval = get_query_retrieval(
        name="hyde_hybrid",
        collection_name=settings.COLLECTION_NAME,
        vector_store_name="qdrant",
    )

    print(type(retrieval).__name__)

if __name__ == "__main__":
    run_pymilvus()
# uv run python -m app.main