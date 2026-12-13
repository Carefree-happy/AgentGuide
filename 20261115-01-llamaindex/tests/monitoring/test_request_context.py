from app.monitoring.context import get_metrics
from app.util.agents import agent


def test_ask_rag_creates_and_resets_context(monkeypatch):
    """验证 ask_rag 创建监控上下文并在结束后恢复。"""

    captured = {}

    def mock_ask_rag(**kwargs):
        metrics = get_metrics()

        assert metrics is not None

        captured["metrics"] = metrics

        return "测试回答"

    def mock_log_metrics(metrics, status="success"):
        captured["logged_metrics"] = metrics
        captured["status"] = status

    monkeypatch.setattr(agent, "_ask_rag", mock_ask_rag)
    monkeypatch.setattr(agent, "log_metrics", mock_log_metrics)

    assert get_metrics() is None

    result = agent.ask_rag(
        question="测试问题",
        strategy="multi_query",
    )

    assert result == "测试回答"
    assert captured["metrics"] is captured["logged_metrics"]
    assert captured["status"] == "success"

    assert captured["metrics"].query_strategy == "multi_query"
    assert captured["metrics"].retrieval_strategy == "hybrid"

    # 请求结束后，上下文恢复
    assert get_metrics() is None


def test_ask_rag_resets_context_on_exception(monkeypatch):
    """验证业务异常时也能恢复监控上下文。"""

    def mock_ask_rag(**kwargs):
        raise ValueError("测试异常")

    monkeypatch.setattr(agent, "_ask_rag", mock_ask_rag)

    captured = {}

    def mock_log_metrics(metrics, status="success"):
        captured["status"] = status

    monkeypatch.setattr(agent, "log_metrics", mock_log_metrics)

    try:
        agent.ask_rag(question="测试问题")
    except ValueError:
        pass
    else:
        raise AssertionError("预期抛出 ValueError")

    assert captured["status"] == "error"
    assert get_metrics() is None

# uv run pytest tests/monitoring/test_request_context.py -v