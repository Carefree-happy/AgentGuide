
from langchain_core.messages import HumanMessage, SystemMessage

from app.memory.store import save_memory, load_memory
from app.llm import llm

save_memory({
    "name": "小明",
    "hobby": "徒步"
})

# 1. 加载长期记忆
memory = load_memory()

# 2. 将记忆转换成模型能够理解的上下文
system_message = SystemMessage(
    content=f"""
你是一个个人助理。
以下是已经保存的用户信息：

{memory}

回答问题时，可以参考这些信息。
如果没有相关信息，不要编造。
"""
)

# 3. 创建全新的对话
messages = [
    system_message,
    HumanMessage(content="我是谁？我喜欢什么运动？")
]

# 4. 调用模型
response = llm.invoke(messages)

print("Agent 回答：")
print(response.content)



# uv run pytest tests/react/test_memory_long.py -v
