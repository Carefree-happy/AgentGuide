from types import SimpleNamespace

import pytest
import requests

import app.U as U
import app.agent as agent
from app.U import CircuitBreaker, CircuitState, invoke_with_retry, CircuitOpenError
from app.tools.thread_pool import TOOL_EXECUTOR_GROUPS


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

    monkeypatch.setitem(
        TOOL_EXECUTOR_GROUPS,
        "test_config_tool",
        "http",
    )

    with pytest.raises(requests.exceptions.HTTPError):
        agent.execute_tool(
            tool,
            {},
            use_resilience=True,
        )

    # 配置 max_retries=0，HTTP 503 也只执行一次。
    assert tool.calls == 1

    # 一次逻辑调用最终失败，只累计一次
    breaker = agent.get_circuit_breaker("test_config_tool")
    assert breaker.failure_count == 1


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

    execute.name = "get_weather"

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

# 一次逻辑调用失败，failure_count 只增加 1
def test_circuit_breaker_counts_final_failure_once():
    """三次 Retry 全部失败，Breaker 只累计一次。"""

    class FakeTool:
        name = "fake_tool"

        def __init__(self):
            self.call_count = 0

        def invoke(self, args):
            self.call_count += 1
            raise TimeoutError("请求超时")

    tool = FakeTool()

    breaker = CircuitBreaker(
        failure_threshold=5,
        recovery_timeout=10,
    )

    with pytest.raises(TimeoutError):
        invoke_with_retry(
            tool,
            {},
            max_retries=2,
            base_delay=0,
            max_delay=0,
            breaker=breaker,
        )

    assert tool.call_count == 3
    assert breaker.failure_count == 1
    assert breaker.state == CircuitState.CLOSED

# 一次逻辑调用失败，failure_count 只增加 1, 且达到阈值后，熔断器状态为 OPEN
def test_circuit_breaker_threshold_counts_logical_failures(monkeypatch):

    monkeypatch.setattr(U.time, "sleep", lambda _: None)

    class FakeTool:
        name = "fake_tool"

        def __init__(self):
            self.calls = 0

        def invoke(self, args):
            self.calls += 1
            raise make_http_error(503)

    tool = FakeTool()

    breaker = CircuitBreaker(
        failure_threshold=2,
        recovery_timeout=10,
    )

    # 第一次逻辑调用：内部重试 3 次
    with pytest.raises(requests.exceptions.HTTPError):
        U.invoke_with_retry(
            tool,
            {},
            max_retries=2,
            base_delay=0,
            max_delay=0,
            breaker=breaker,
        )

    assert tool.calls == 3
    assert breaker.failure_count == 1
    assert breaker.state == CircuitState.CLOSED

    # 第二次逻辑调用：内部再重试 3 次
    with pytest.raises(requests.exceptions.HTTPError):
        U.invoke_with_retry(
            tool,
            {},
            max_retries=2,
            base_delay=0,
            max_delay=0,
            breaker=breaker,
        )

    assert tool.calls == 6
    assert breaker.failure_count == 2
    assert breaker.state == CircuitState.OPEN

    # 第三次逻辑调用：熔断器直接拒绝，不执行工具
    with pytest.raises(CircuitOpenError):
        U.invoke_with_retry(
            tool,
            {},
            max_retries=2,
            base_delay=0,
            max_delay=0,
            breaker=breaker,
        )

    assert tool.calls == 6


# 恢复探测失败：重新进入 OPEN 状态
def test_circuit_breaker_probe_failure_reopens(monkeypatch):

    current_time = [100.0]

    monkeypatch.setattr(
        U.time,
        "monotonic",
        lambda: current_time[0],
    )
    monkeypatch.setattr(U.time, "sleep", lambda _: None)

    class FakeTool:
        name = "fake_tool"

        def __init__(self):
            self.calls = 0

        def invoke(self, args):
            self.calls += 1
            raise make_http_error(503)

    tool = FakeTool()

    breaker = CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=10,
    )

    # 第一次调用失败，打开熔断器
    with pytest.raises(requests.exceptions.HTTPError):
        U.invoke_with_retry(
            tool,
            {},
            max_retries=0,
            breaker=breaker,
        )

    assert breaker.state == CircuitState.OPEN
    assert breaker.failure_count == 1

    # 时间前进 11 秒，允许恢复探测
    current_time[0] += 11

    # 恢复探测失败，重新进入 OPEN
    with pytest.raises(requests.exceptions.HTTPError):
        U.invoke_with_retry(
            tool,
            {},
            max_retries=0,
            breaker=breaker,
        )

    assert tool.calls == 2
    assert breaker.state == CircuitState.OPEN
    assert breaker.failure_count == 1

    # 重新熔断后，再次请求应被拒绝
    with pytest.raises(CircuitOpenError):
        U.invoke_with_retry(
            tool,
            {},
            max_retries=0,
            breaker=breaker,
        )

    assert tool.calls == 2

# 恢复探测成功：关闭熔断器，清零失败次数
def test_circuit_breaker_probe_success_closes(monkeypatch):

    current_time = [100.0]

    monkeypatch.setattr(
        U.time,
        "monotonic",
        lambda: current_time[0],
    )
    monkeypatch.setattr(U.time, "sleep", lambda _: None)

    class FakeTool:
        name = "fake_tool"

        def __init__(self):
            self.calls = 0
            self.should_fail = True

        def invoke(self, args):
            self.calls += 1

            if self.should_fail:
                raise make_http_error(503)

            return "success"

    tool = FakeTool()

    breaker = CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=10,
    )

    # 首次调用失败，打开熔断器
    with pytest.raises(requests.exceptions.HTTPError):
        U.invoke_with_retry(
            tool,
            {},
            max_retries=0,
            breaker=breaker,
        )

    assert breaker.state == CircuitState.OPEN

    # 等待恢复时间过去
    current_time[0] += 11

    # 模拟服务恢复
    tool.should_fail = False

    result = U.invoke_with_retry(
        tool,
        {},
        max_retries=0,
        breaker=breaker,
    )

    assert result == "success"
    assert breaker.state == CircuitState.CLOSED
    assert breaker.failure_count == 0
    assert breaker.last_failure_time is None

# 验证 HALF_OPEN 并发安全
def test_circuit_breaker_allows_only_one_half_open_probe(monkeypatch):

    import threading

    current_time = [100.0]

    monkeypatch.setattr(
        U.time,
        "monotonic",
        lambda: current_time[0],
    )

    breaker = CircuitBreaker(
        failure_threshold=1,
        recovery_timeout=10,
    )

    # 先制造一次失败，打开熔断器
    def failing_tool(args):
        raise make_http_error(503)

    with pytest.raises(requests.exceptions.HTTPError):
        breaker.call(failing_tool, {})

    assert breaker.state == CircuitState.OPEN

    # 时间前进，允许恢复探测
    current_time[0] += 11

    probe_started = threading.Event()
    release_probe = threading.Event()
    results = []

    def successful_probe(args):
        probe_started.set()
        release_probe.wait(timeout=3)
        return "success"

    def first_request():
        try:
            results.append(
                breaker.call(successful_probe, {})
            )
        except Exception as exc:
            results.append(exc)

    thread = threading.Thread(target=first_request)
    thread.start()

    try:
        # 等待第一个请求进入 HALF_OPEN
        assert probe_started.wait(timeout=3)

        assert breaker.state == CircuitState.HALF_OPEN

        # 第二个请求应该被拒绝
        with pytest.raises(CircuitOpenError):
            breaker.call(successful_probe, {})

    finally:
        release_probe.set()
        thread.join(timeout=3)

    assert not thread.is_alive()
    assert results == ["success"]
    assert breaker.state == CircuitState.CLOSED
    assert breaker.failure_count == 0
# PYTHONPATH=. uv run pytest tests/agent/test_agent_resilience.py -v -s