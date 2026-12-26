
from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from app.llm import llm
from app.tools.weather import (get_weather, recommend_activity)
from app.tools.database import query_database
from app.tools.api import get_post
from app.tools.memory import search_personal_memory

# 统一工具注册
DEFAULT_TOOLS = [
    get_weather,
    recommend_activity,
    query_database,
    get_post,
    search_personal_memory,
]

SYSTEM_PROMPT = """
你是一个可靠的智能个人助理，可以使用以下工具帮助用户：

1. get_weather：查询指定城市的天气。
2. recommend_activity：根据天气推荐活动。
3. query_database：执行数据库查询。
4. get_post：根据文章 ID 查询文章。
5. search_personal_memory：查询用户过去分享的个人信息、
   兴趣、学习目标和历史偏好。

工具使用规则：

- 根据用户问题选择合适的工具。
- 需要多个工具时，可以连续调用多个工具。
- 工具返回错误时，根据错误信息决定是否继续。
- 不要编造工具查询结果。
- 涉及用户过去分享的信息时，必须调用
  search_personal_memory。
- 回答个人历史问题时，只能依据检索到的记忆。
- 如果没有找到相关记忆，明确说明不知道。
- 不要把检索不到的信息推测成用户的个人信息。
- 不需要工具时，直接回答用户。
"""

def run_agent(
    question: str,
    tools: list | None = None,
    system_prompt: str = SYSTEM_PROMPT,
    max_steps: int = 5,
) -> str:
    """统一 ReAct Agent。"""

    if max_steps <= 0:
        raise ValueError("max_steps 必须大于 0")

    # 1. 选择工具
    if tools is None:
        tools = DEFAULT_TOOLS

    # 2. 建立工具名称映射
    tools_by_name = {
        tool.name: tool
        for tool in tools
    }

     # 3. 将工具绑定到 LLM
    llm_with_tools = llm.bind_tools(tools)

    # 4. 初始化消息
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=question),
    ]

# 5. ReAct 循环
    for step in range(max_steps):

        print(f"\n========== 第 {step + 1} 轮 ==========")

        # LLM 决定下一步
        response = llm_with_tools.invoke(messages)

        messages.append(response)

        # 没有工具调用，说明 Agent 已经得到最终回答
        if not response.tool_calls:
            return response.content

        # 6. 执行工具调用
        for call in response.tool_calls:

            tool_name = call["name"]
            tool_args = call["args"]

            print(f"调用工具：{tool_name}")
            print(f"工具参数：{tool_args}")

            tool = tools_by_name.get(tool_name)

            if tool is None:
                result = f"工具不存在：{tool_name}"
            else:
                try:
                    result = tool.invoke(tool_args)
                except Exception as e:
                    result = f"工具执行失败：{type(e).__name__}: {e}"

            print(f"工具结果：{result}")

            # 7. 将工具结果交还给 LLM
            messages.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=call["id"],
                )
            )

    return f"Agent 达到最大执行轮数 {max_steps}，未能完成任务。"
