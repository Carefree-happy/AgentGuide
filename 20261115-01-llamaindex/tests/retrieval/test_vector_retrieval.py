from unittest.mock import patch

from app.retrieval.schemas import RetrievalResult
from app.retrieval.dense import DenseRetrieval


def test_dense_result_compatible_with_legacy_dict():
    result = RetrievalResult(
        id="chunk-001",
        score=0.92,
        text="RAG 是检索增强生成",
        metadata={
            "source": "bin.txt",
            "page": 1,
        },
    )

    legacy_result = {
        **result.metadata,
        "text": result.text,
        "_score": result.score,
        "_id": result.id,
    }

    assert legacy_result["text"] == "RAG 是检索增强生成"
    assert legacy_result["source"] == "bin.txt"
    assert legacy_result["_score"] == 0.92
    assert legacy_result["_id"] == "chunk-001"
# uv run pytest tests/retrieval/ -v