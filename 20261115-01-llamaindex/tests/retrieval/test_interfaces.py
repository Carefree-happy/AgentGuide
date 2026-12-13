
from app.retrieval.interfaces import VectorStore
from app.retrieval.schemas import RetrievalResult


class FakeVectorStore:

    def search(
        self,
        collection_name: str,
        vector: list[float],
        top_k: int = 20,
    ) -> list[RetrievalResult]:
        return [
            RetrievalResult(
                id="test-001",
                score=0.95,
                text="测试文本",
            )
        ]


def test_fake_store_implements_protocol():
    store: VectorStore = FakeVectorStore()

    results = store.search(
        collection_name="test",
        vector=[0.1, 0.2],
        top_k=5,
    )

    assert len(results) == 1
    assert results[0].id == "test-001"
# uv run pytest tests/retrieval/test_interfaces.py -v