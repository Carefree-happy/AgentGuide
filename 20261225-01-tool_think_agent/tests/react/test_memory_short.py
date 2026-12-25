
from langchain_core.messages import HumanMessage
from app.llm import llm

# messages = [
#     HumanMessage(content="我叫小明，我喜欢徒步。")
# ]

# # 第一轮：让模型接收信息
# response = llm.invoke(messages)
# messages.append(response)

# print("第一轮回答：")
# print(response.content)

# # 第二轮：测试是否记得之前的信息
# messages.append(
#     HumanMessage(content="我叫什么名字？我喜欢什么运动？")
# )

messages = [
    HumanMessage(content="我叫什么名字？我喜欢什么运动？")
]

response = llm.invoke(messages)

print("\n第二轮回答：")
print(response.content)

# uv run pytest tests/react/test_memory_short.py -v