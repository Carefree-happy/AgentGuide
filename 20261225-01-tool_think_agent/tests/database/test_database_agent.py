from langchain_core.messages import SystemMessage,HumanMessage, ToolMessage
from app.llm import llm
from app.tools.weather import get_weather, recommend_activity
from app.tools.database import query_database
from app.tools.api import get_post


def run_agent(question: str, max_steps: int = 5):
    # 1. 注册工具
    tools = [get_weather, recommend_activity, query_database, get_post]
    tools_by_name = {tool.name: tool for tool in tools}

    # 2. 绑定工具
    llm_with_tools = llm.bind_tools(tools)

    # 3. 初始化对话
    messages = [
        SystemMessage(
            content="你是一个智能助手，可以使用天气查询、数据库查询和文章查询工具回答用户问题。"
        ),
        HumanMessage(content=question),
    ]

    # 4. ReAct 循环
    for step in range(max_steps):
        print(f"\n========== 第 {step + 1} 轮 ==========")

        # LLM 决定下一步
        ai_message = llm_with_tools.invoke(messages)
        messages.append(ai_message)

        # 没有工具调用，说明模型准备直接回答
        if not ai_message.tool_calls:
            print("\nAgent 最终回答：")
            print(ai_message.content)
            return ai_message.content

        # Python 执行模型请求的工具
        for tool_call in ai_message.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]

            print(f"调用工具：{tool_name}")
            print(f"工具参数：{tool_args}")

            tool = tools_by_name.get(tool_name)

            if tool is None:
                result = f"错误：不存在工具 {tool_name}"
            else:
                try:
                    result = tool.invoke(tool_args)
                except Exception as e:
                    result = f"工具执行失败：{e}"

            print(f"工具结果：{result}")

            # 将工具结果交还给 LLM
            messages.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=tool_call["id"],
                )
            )

    print(f"\n达到最大执行轮数 {max_steps}，停止 Agent。")
    return "任务未能在最大执行轮数内完成。"


run_agent("查询上海天气，并查询 ID 为 999999 的文章。")

# PYTHONPATH=. uv run python tests/database/test_database_agent.py