
from typing import Type

from pydantic import BaseModel

from langchain_core.messages import (HumanMessage, SystemMessage, ToolMessage,)

from app.llm import llm
from app.U import (CircuitBreaker, CircuitOpenError, invoke_with_retry, invoke_with_timeout,)

from app.tools.weather import (get_weather,recommend_activity,)
from app.tools.database import query_database
from app.tools.api import get_post
from app.tools.memory import search_personal_memory
from app.tools.config import TOOL_CONFIG


# ============================================================
# 1. 工具注册
# ============================================================

DEFAULT_TOOLS = [
    get_weather,
    recommend_activity,
    query_database,
    get_post,
    search_personal_memory,
]

SYSTEM_PROMPT = """
你是一个可靠的智能个人助理。

你可以使用以下工具：

1. get_weather：查询指定城市的天气。
2. recommend_activity：根据天气推荐活动。
3. query_database：查询数据库。
4. get_post：根据文章 ID 查询文章。
5. search_personal_memory：查询用户过去分享的个人信息、
   兴趣、学习目标和历史偏好。

工具使用规则：

- 根据用户问题选择合适的工具。
- 需要多个工具时，可以连续调用多个工具。
- 工具返回错误时，根据错误信息决定是否继续。
- 不要编造工具查询结果。
- 涉及用户过去分享的信息时，必须调用 search_personal_memory。
- 回答个人历史问题时，只能依据检索到的记忆。
- 如果没有找到相关记忆，明确说明不知道。
- 不需要工具时，直接回答用户。
"""


# ============================================================
# 2. 工具级熔断器
# ============================================================

_circuit_breakers = {}


def get_circuit_breaker(
    tool_name: str,
    failure_threshold: int = 3,
    recovery_timeout: int = 10,
) -> CircuitBreaker:

    if tool_name not in _circuit_breakers:
        _circuit_breakers[tool_name] = CircuitBreaker(
            failure_threshold=failure_threshold,
            recovery_timeout=recovery_timeout,
        )

    return _circuit_breakers[tool_name]


# ============================================================
# 3. Timeout 适配器
# ============================================================

class TimeoutToolAdapter:
    """让现有 LangChain Tool 支持超时执行。"""

    def __init__(self, tool, timeout: int):
        self.tool = tool
        self.timeout = timeout

    def invoke(self, args):
        return invoke_with_timeout(
            self.tool,
            args,
            timeout=self.timeout,
        )


# ============================================================
# 4. 统一工具执行器
# ============================================================

def execute_tool(
    tool,
    args: dict,
    timeout: float | None = None,
    max_retries: int | None = None,
    use_resilience: bool = True,
):
    """
    统一执行工具。

    未显式传入 timeout / max_retries 时，
    使用 app/tools/config.py 中的工具级配置。
    """

    if not use_resilience:
        return tool.invoke(args)

    config = TOOL_CONFIG.get(
        tool.name,
        {
            "timeout": 10,
            "max_retries": 0,
        },
    )

    actual_timeout = (
        config["timeout"]
        if timeout is None
        else timeout
    )

    actual_max_retries = (
        config["max_retries"]
        if max_retries is None
        else max_retries
    )

    if actual_timeout <= 0:
        raise ValueError("timeout 必须大于 0")

    if actual_max_retries < 0:
        raise ValueError("max_retries 不能小于 0")

    breaker = get_circuit_breaker(tool.name)

    # 先包装 Timeout，再由 Retry 和 Circuit Breaker 调度
    timeout_tool = TimeoutToolAdapter(
        tool,
        timeout=actual_timeout,
    )

    return invoke_with_retry(
        timeout_tool,
        args,
        max_retries=actual_max_retries,
        breaker=breaker,
    )


# ============================================================
# 5. 统一 ReAct Agent
# ============================================================

def run_agent(
    question: str,
    tools: list | None = None,
    system_prompt: str = SYSTEM_PROMPT,
    max_steps: int = 5,
    use_resilience: bool = True,
    timeout: float | None = None,
    max_retries: int | None = None,
    response_format: Type[BaseModel] | None = None,
):
    """
    统一 ReAct Agent。

    参数：
        question:
            用户问题。

        tools:
            可选工具列表，默认使用 DEFAULT_TOOLS。

        max_steps:
            Agent 最大推理轮数。

        use_resilience:
            是否启用 Timeout、Retry、Circuit Breaker。

        timeout:
            可选的统一超时覆盖值。
            不传时使用工具级配置。

        max_retries:
            可选的统一重试次数覆盖值。
            不传时使用工具级配置。
            0 表示不重试，但仍然执行一次。

        response_format:
            None：返回普通文本。
            Pydantic Model：返回结构化对象。
    """

    if max_steps <= 0:
        raise ValueError("max_steps 必须大于 0")

    if timeout is not None and timeout <= 0:
        raise ValueError("timeout 必须大于 0")

    if max_retries is not None and max_retries < 0:
        raise ValueError("max_retries 不能小于 0")

    # 1. 注册工具
    if tools is None:
        tools = DEFAULT_TOOLS

    tools_by_name = {
        tool.name: tool
        for tool in tools
    }

    # 2. 绑定工具
    llm_with_tools = llm.bind_tools(tools)

    # 3. 初始化对话
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=question),
    ]

    # 4. ReAct 循环
    for step in range(max_steps):

        print(f"\n========== 第 {step + 1} 轮 ==========")

        response = llm_with_tools.invoke(messages)

        # 没有工具调用，说明模型已经准备回答
        if not response.tool_calls:

            # 普通文本输出
            if response_format is None:
                return response.content

            # 结构化输出
            structured_llm = llm.with_structured_output(
                response_format
            )

            return structured_llm.invoke(messages)

        # 保存 AI 工具调用消息
        messages.append(response)

        # 5. 执行工具
        for call in response.tool_calls:

            tool_name = call["name"]
            tool_args = call["args"]

            print(f"调用工具：{tool_name}")
            print(f"工具参数：{tool_args}")

            tool = tools_by_name.get(tool_name)

            if tool is None:
                result = f"工具不存在：{tool_name}"
                status = "error"
            else:
                try:
                    result = execute_tool(
                        tool=tool,
                        args=tool_args,
                        timeout=timeout,
                        max_retries=max_retries,
                        use_resilience=use_resilience,
                    )
                    status = "success"

                except CircuitOpenError as exc:
                    result = (
                        f"[TOOL_EXECUTION_ERROR] "
                        f"工具熔断，暂时不可用：{exc}"
                    )
                    status = "error"

                except Exception as exc:
                    result = (
                        f"[TOOL_EXECUTION_ERROR] "
                        f"工具执行失败："
                        f"{type(exc).__name__}: {exc}"
                    )
                    status = "error"

            print(f"工具结果：{result}")

            # 6. 将工具结果反馈给 LLM
            messages.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=call["id"],
                    status=status,
                )
            )

    return f"Agent 达到最大执行轮数 {max_steps}，未能完成任务。"
