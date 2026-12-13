
from unittest.mock import patch

from app.retrieval.dense import DenseRetrieval
from app.retrieval.schemas import RetrievalResult


class FakeVectorStore:

    def search(
        self,
        collection_name: str,
        vector: list[float],
        top_k: int = 20,
    ) -> list[RetrievalResult]:

        assert collection_name == "rag_docs"
        assert vector == [0.1, 0.2, 0.3]
        assert top_k == 5

        return [
            RetrievalResult(
                id="test-001",
                score=0.95,
                text="RAG 是检索增强生成技术",
                metadata={"source": "test.txt"},
            )
        ]


@patch(
    "app.retrieval.dense.embedding_batch",
    return_value=[[0.1, 0.2, 0.3]],
)
def test_dense_search(mock_embedding):

    retrieval = DenseRetrieval(
        vector_store=FakeVectorStore(),
        collection_name="rag_docs",
    )

    results = retrieval.search(
        query="什么是 RAG？",
        top_k=5,
    )

    mock_embedding.assert_called_once_with(["什么是 RAG？"])

    assert len(results) == 1
    assert results[0].id == "test-001"
    assert results[0].score == 0.95
# uv run pytest tests/retrieval/test_dense.py -v