import pytest

from app.retrieval.adapters.qdrant import QdrantAdapter
from app.retrieval.adapters.milvus import MilvusAdapter
from app.retrieval.bm25 import BM25Retrieval
from app.util.config.settings import settings


QUERY = "阿宾 高中 学校 学生"


@pytest.mark.parametrize(
    "store_name",
    ["qdrant", "milvus"],
)
def test_real_bm25_search(store_name):
    if store_name == "qdrant":
        adapter = QdrantAdapter()
    else:
        adapter = MilvusAdapter()

    retrieval = BM25Retrieval(
        vector_store=adapter,
        collection_name=settings.COLLECTION_NAME,
    )

    results = retrieval.search(
        query=QUERY,
        top_k=5,
    )

    print(f"\n========== {store_name.upper()} BM25 ==========")

    for item in results:
        print({
            "id": item.id,
            "score": item.score,
            "source": item.metadata.get("source"),
            "text": item.text[:150],
        })

    assert isinstance(results, list)

    for item in results:
        assert item.id
        assert isinstance(item.score, float)
        assert item.text.strip()

# uv run pytest tests/retrieval/test_bm25_integration.py -v -s