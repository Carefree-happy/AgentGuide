
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.retrieval.schemas import RetrievalResult
from app.util.agents import agent


@pytest.fixture
def mock_rag_dependencies(monkeypatch):
    """
    创建 ask_rag() 的模拟依赖。

    目的：
    1. 不连接真实向量数据库。
    2. 不调用真实 Embedding 和 LLM。
    3. 不执行真实 Reranker。
    4. 只测试 ask_rag() 自身的业务流程。
    """

    # 模拟统一检索对象
    retrieval = Mock()

    # 模拟检索返回结果
    # 保持真实 RetrievalResult 的数据结构
    retrieval.search.return_value = [
        RetrievalResult(
            id="doc-1",
            score=0.9,
            text="这是测试知识库内容",
            metadata={
                "source": "test.pdf",
                "page": 1,
            },
        )
    ]

    # 模拟检索工厂
    # 无论传入哪种策略，都返回上面的模拟检索对象
    get_retrieval = Mock(return_value=retrieval)

    # 模拟 Reranker
    # side_effect 让它原样返回 context_items，
    # 避免引入真实重排逻辑
    rerank = Mock(
        side_effect=lambda question, context_items, top_n: context_items
    )

    # 模拟检索结果检查函数
    inspect = Mock()

    # 模拟 LLM 返回结果
    # SimpleNamespace 用于构造具有 text、raw 等属性的对象
    response = SimpleNamespace(
        text="这是测试回答",
        raw={"test": True},
        additional_kwargs={},
    )

    # 模拟带重试机制的 LLM 调用
    retry = Mock(return_value=response)

    # 将 agent 模块中的真实依赖替换为 Mock
    # ask_rag() 执行时就不会访问真实外部服务
    monkeypatch.setattr(agent, "get_query_retrieval", get_retrieval)
    monkeypatch.setattr(agent, "rerank_context", rerank)
    monkeypatch.setattr(agent, "inspect_results", inspect)
    monkeypatch.setattr(agent, "call_with_retry", retry)

    # 将模拟对象返回给测试函数，方便检查调用情况
    return {
        "retrieval": retrieval,
        "get_retrieval": get_retrieval,
        "rerank": rerank,
        "inspect": inspect,
        "retry": retry,
    }


@pytest.mark.parametrize(
    # 参数化测试：strategy、retrieval_type、预期工厂名称
    # 一次测试函数覆盖六种检索组合
    ("strategy", "retrieval_type", "expected_name"),
    [
        ("normal", "dense", "simple_dense"),
        ("normal", "bm25", "simple_bm25"),
        ("normal", "hybrid", "simple_hybrid"),
        ("multi_query", "dense", "multi_query"),
        ("hyde", "dense", "hyde"),
        ("hyde", "hybrid", "hyde_hybrid"),
    ],
)
def test_ask_rag_strategy_combinations(
    mock_rag_dependencies,
    strategy,
    retrieval_type,
    expected_name,
):
    """验证六种检索组合是否正确进入对应的检索策略。"""

    question = "什么是 RAG？"
    top_k = 10

    # 执行 RAG 主入口
    answer = agent.ask_rag(
        question=question,
        strategy=strategy,
        retrieval_type=retrieval_type,
        top_k=top_k,
    )

    dependencies = mock_rag_dependencies

    # 验证一：检索工厂是否被调用一次
    dependencies["get_retrieval"].assert_called_once()

    # 验证二：工厂是否选择了正确的检索策略
    assert (
        dependencies["get_retrieval"].call_args.kwargs["name"]
        == expected_name
    )

    # 验证三：检索是否使用原始问题和指定的 top_k
    dependencies["retrieval"].search.assert_called_once_with(
        query=question,
        top_k=top_k,
    )

    # 验证四：Reranker 是否被调用一次
    dependencies["rerank"].assert_called_once()

    # 验证五：Reranker 始终使用用户原始问题
    # 尤其重要：HyDE 不能把假设性文档传给 Reranker
    assert dependencies["rerank"].call_args.kwargs["question"] == question

    # 验证六：Reranker 的重排数量是否为 5
    assert dependencies["rerank"].call_args.kwargs["top_n"] == 5

    # 验证七：最终 LLM 调用是否执行
    dependencies["retry"].assert_called_once()

    # 验证八：ask_rag() 是否返回 LLM 的回答文本
    assert answer == "这是测试回答"


@pytest.mark.parametrize(
    # 不支持的策略组合
    ("strategy", "retrieval_type"),
    [
        ("unknown", "dense"),
        ("normal", "unknown"),
        ("hyde", "bm25"),
    ],
)
def test_ask_rag_unsupported_strategy(strategy, retrieval_type):
    """验证不支持的策略组合会抛出 ValueError。"""

    with pytest.raises(ValueError):
        agent.ask_rag(
            question="什么是 RAG？",
            strategy=strategy,
            retrieval_type=retrieval_type,
        )


def test_ask_rag_empty_llm_response(mock_rag_dependencies):
    """验证 LLM 返回空字符串时，RAG 主入口会主动报错。"""

    # 将模拟 LLM 响应修改为空白字符串
    mock_rag_dependencies["retry"].return_value.text = "   "

    # 预期 ask_rag() 抛出指定 ValueError
    with pytest.raises(ValueError, match="LLM 返回了空回答"):
        agent.ask_rag(
            question="什么是 RAG？",
            strategy="normal",
            retrieval_type="dense",
        )
