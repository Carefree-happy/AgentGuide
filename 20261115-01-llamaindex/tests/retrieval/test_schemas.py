
import pytest

from app.retrieval.schemas import RetrievalResult, QueryResult

def test_retrieval_result():
    # 创建一个 RetrievalResult 实例，包含 ID、分数、文本内容和元数据
    result = RetrievalResult(
        id="chunk-001",          # 设置文档块的唯一标识符
        score=0.92,
        text="RAG 是检索增强生成技术",
        metadata={
            "source": "rag.pdf",
            "page": 10,
        },
    )

    assert result.id == "chunk-001"
    assert result.score == 0.92
    assert result.text == "RAG 是检索增强生成技术"
    assert result.metadata["source"] == "rag.pdf"


def test_metadata_default():
    result = RetrievalResult(
        id="chunk-002",
        score=0.85,
        text="测试文本",
    )

    assert result.metadata == {}


def test_query_result():
    result = QueryResult(
        queries=(" 什么是 RAG？ ", "什么是向量检索？")
    )

    assert result.queries == (
        "什么是 RAG？",
        "什么是向量检索？",
    )


def test_query_result_removes_empty_queries():
    result = QueryResult(
        queries=("什么是 RAG？", " ", "")
    )

    assert result.queries == ("什么是 RAG？",)


def test_query_result_rejects_empty_queries():
    with pytest.raises(ValueError):
        QueryResult(queries=("", " "))


def test_query_result_is_immutable():
    result = QueryResult(queries=("什么是 RAG？",))

    with pytest.raises(AttributeError):
        result.queries = ("新的问题",)
# uv run pytest tests/retrieval/test_schemas.py -v