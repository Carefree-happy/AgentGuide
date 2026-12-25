from langchain_core.messages import HumanMessage

from app.tools.weather import get_weather, recommend_activity
from app.tools.api import get_post
from app.llm import llm

# 1. 注册工具
tools = [get_weather, recommend_activity, get_post]

tool_map = {
    tool.name: tool
    for tool in tools
}

# 2. 将工具绑定给模型
model = llm.bind_tools(tools)

# 3. 初始化对话
messages = [
    HumanMessage(
        content="请查询编号为 1 的文章，并总结文章的主要内容。"
    )
]

# 4. Agent 执行循环
max_steps = 5

for step in range(max_steps):
    print(f"\n========== 第 {step + 1} 轮 ==========")

    # 模型思考并决定是否调用工具
    response = model.invoke(messages)
    messages.append(response)

    # 没有工具调用，说明模型决定结束
    if not response.tool_calls:
        print("Agent 最终回答：")
        print(response.content)
        break

    # 执行模型请求的工具
    for tool_call in response.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]

        print(f"调用工具：{tool_name}")
        print(f"工具参数：{tool_args}")

        selected_tool = tool_map.get(tool_name)

        if selected_tool is None:
            result = f"工具不存在：{tool_name}"
        else:
            try:
                result = selected_tool.invoke(tool_args)
            except Exception as exc:
                result = f"工具执行失败：{exc}"

        print(f"工具结果：{result}")

        # 将工具结果交还给模型
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call["id"],
                "content": str(result),
            }
        )

else:
    print("Agent 已达到最大执行轮数。")

# uv run pytest tests/test_api_agent.py -v
