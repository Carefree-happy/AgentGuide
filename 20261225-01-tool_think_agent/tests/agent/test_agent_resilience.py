from types import SimpleNamespace

import pytest
import requests

import app.U as U
import app.agent as agent


class FakeTool:

    def __init__(self, name, func):
        self.name = name
        self.func = func
        self.calls = 0

    def invoke(self, args):
        self.calls += 1
        return self.func(args)


def make_http_error(status_code: int):
    response = requests.Response()
    response.status_code = status_code

    return requests.exceptions.HTTPError(
        f"HTTP {status_code}",
        response=response,
    )


# ============================================================
# 1. HTTP 404 不重试
# ============================================================

def test_http_404_no_retry(monkeypatch):

    monkeypatch.setattr(U.time, "sleep", lambda _: None)

    tool = FakeTool(
        "get_post",
        lambda args: (_ for _ in ()).throw(
            make_http_error(404)
        ),
    )

    with pytest.raises(requests.exceptions.HTTPError):
        U.invoke_with_retry(
            tool,
            {"post_id": 999999},
            max_retries=2,
        )

    assert tool.calls == 1


# ============================================================
# 2. HTTP 503 可以重试
# ============================================================

def test_http_503_retry(monkeypatch):

    monkeypatch.setattr(U.time, "sleep", lambda _: None)

    def execute(args):
        if tool.calls == 1:
            raise make_http_error(503)

        return "success"

    tool = FakeTool("get_post", execute)

    result = U.invoke_with_retry(
        tool,
        {"post_id": 1},
        max_retries=2,
    )

    assert result == "success"
    assert tool.calls == 2


# ============================================================
# 3. max_retries=0 仍然执行一次
# ============================================================

def test_zero_retries_executes_once():

    tool = FakeTool(
        "test_tool",
        lambda args: "success",
    )

    result = U.invoke_with_retry(
        tool,
        {},
        max_retries=0,
    )

    assert result == "success"
    assert tool.calls == 1


# ============================================================
# 4. 普通业务异常不重试
# ============================================================

def test_unknown_exception_no_retry():

    tool = FakeTool(
        "test_tool",
        lambda args: (_ for _ in ()).throw(
            ValueError("参数错误")
        ),
    )

    with pytest.raises(ValueError):
        U.invoke_with_retry(
            tool,
            {},
            max_retries=2,
        )

    assert tool.calls == 1


# ============================================================
# 5. HTTP 404 不累计熔断失败次数
# ============================================================

def test_http_404_does_not_trip_breaker():

    breaker = U.CircuitBreaker(
        failure_threshold=2,
        recovery_timeout=10,
    )

    tool = FakeTool(
        "get_post",
        lambda args: (_ for _ in ()).throw(
            make_http_error(404)
        ),
    )

    with pytest.raises(requests.exceptions.HTTPError):
        breaker.call(tool.invoke, {})

    assert breaker.failure_count == 0
    assert breaker.state == U.CircuitState.CLOSED


# ============================================================
# 6. execute_tool 使用工具级配置
# ============================================================

def test_execute_tool_uses_tool_config(monkeypatch):

    monkeypatch.setattr(U.time, "sleep", lambda _: None)

    agent._circuit_breakers.clear()

    tool = FakeTool(
        "test_config_tool",
        lambda args: (_ for _ in ()).throw(
            make_http_error(503)
        ),
    )

    monkeypatch.setitem(
        agent.TOOL_CONFIG,
        "test_config_tool",
        {
            "timeout": 5,
            "max_retries": 0,
        },
    )

    with pytest.raises(requests.exceptions.HTTPError):
        agent.execute_tool(
            tool,
            {},
            use_resilience=True,
        )

    # 配置 max_retries=0，HTTP 503 也只执行一次。
    assert tool.calls == 1


# ============================================================
# 7. Memory 不重复启动超时任务
# ============================================================

def test_memory_timeout_no_retry(monkeypatch):

    agent._circuit_breakers.clear()

    tool = FakeTool(
        "search_personal_memory",
        lambda args: (_ for _ in ()).throw(
            TimeoutError("Memory 内部执行超时")
        ),
    )

    monkeypatch.setitem(
        agent.TOOL_CONFIG,
        "search_personal_memory",
        {
            "timeout": 5,
            "max_retries": 0,
        },
    )

    with pytest.raises(TimeoutError):
        agent.execute_tool(
            tool,
            {"question": "我之前想学习什么？"},
            use_resilience=True,
        )

    assert tool.calls == 1


# ============================================================
# 8. 工具自身抛出的 TimeoutError 不应被误报
# ============================================================

def test_tool_timeout_error_is_preserved():

    def execute():
        raise TimeoutError("工具内部超时")

    with pytest.raises(
        TimeoutError,
        match="工具内部超时",
    ):
        U.invoke_with_timeout(
            execute,
            {},
            timeout=5,
        )


# ============================================================
# 9. Agent 将工具异常标记为 error
# ============================================================

def test_agent_marks_tool_error(monkeypatch):

    captured_messages = []

    class FakeLLM:

        def __init__(self):
            self.round = 0

        def bind_tools(self, tools):
            return self

        def invoke(self, messages):
            self.round += 1

            captured_messages.extend(messages)

            if self.round == 1:
                return SimpleNamespace(
                    tool_calls=[
                        {
                            "name": "search_personal_memory",
                            "args": {
                                "question": "我之前想学习什么？"
                            },
                            "id": "call_001",
                        }
                    ]
                )

            return SimpleNamespace(
                tool_calls=[],
                content="暂时无法查询历史记忆。",
            )

    tool = FakeTool(
        "search_personal_memory",
        lambda args: (_ for _ in ()).throw(
            RuntimeError("Memory 服务不可用")
        ),
    )

    fake_llm = FakeLLM()

    monkeypatch.setattr(agent, "llm", fake_llm)

    result = agent.run_agent(
        question="我之前想学习什么？",
        tools=[tool],
        use_resilience=False,
        max_steps=3,
    )

    assert result == "暂时无法查询历史记忆。"

    tool_messages = [
        message
        for message in captured_messages
        if getattr(message, "tool_call_id", None) == "call_001"
    ]

    assert len(tool_messages) == 1
    assert tool_messages[0].status == "error"
    assert "[TOOL_EXECUTION_ERROR]" in tool_messages[0].content


if __name__ == "__main__":
    raise SystemExit(
        pytest.main([__file__, "-v", "-s"])
    )

# PYTHONPATH=. uv run tests/agent/test_agent_resilience.py -v -s