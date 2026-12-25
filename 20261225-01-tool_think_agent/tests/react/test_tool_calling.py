
from langchain_core.tools import tool
from langchain_core.messages import ToolMessage
from app.llm import llm


@tool
def get_weather(city: str, unit: str = "celsius") -> str:
    """查询指定城市的天气。city 为城市名称，unit 只能是 celsius 或 fahrenheit。"""
    return f"{city} 当前天气：晴天，温度 30°，单位：{unit}"


# 1. 将工具绑定给模型
tools = [get_weather]
model_with_tools = llm.bind_tools(tools)

# 2. 用户提出问题
messages = [
    ("user", "帮我查询新加坡的天气，使用摄氏度。")
]

# 3. 模型决定是否调用工具
response = model_with_tools.invoke(messages)

print("第一轮：模型的工具调用请求")
print(response.tool_calls)

# 4. 执行工具
tool_messages = []

for tool_call in response.tool_calls:
    selected_tool = {
        "get_weather": get_weather,
    }[tool_call["name"]]

    result = selected_tool.invoke(tool_call["args"])

    print("工具执行结果：", result)

    tool_messages.append(
        ToolMessage(
            content=result,
            tool_call_id=tool_call["id"],
        )
    )

# 5. 把模型的工具调用和工具结果交还给模型
messages.append(response)
messages.extend(tool_messages)

# 6. 模型根据工具结果生成最终回答
final_response = model_with_tools.invoke(messages)

print("\n最终回答：")
print(final_response)

# uv run pytest tests/react/test_tool_calling.py -v