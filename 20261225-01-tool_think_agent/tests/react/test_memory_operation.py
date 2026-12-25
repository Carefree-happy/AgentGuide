
import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm import llm
from app.memory.store import apply_memory_operations



def extract_memory_operations(user_message: str) -> dict:
    response = llm.invoke([
        SystemMessage(content="""
你是一个用户记忆管理器。

根据用户消息生成记忆操作。

规则：
1. 用户明确提供的新属性，使用 set。
2. 用户明确新增的爱好，使用 add。
3. 用户明确表示不再拥有或喜欢某项信息，使用 remove。
4. 不要推测用户没有明确表达的信息。
5. 只输出合法 JSON，不要输出 Markdown。

格式：
{
    "set": {},
    "add": {},
    "remove": {}
}

只处理 name 和 hobbies 两种属性。
"""),
        HumanMessage(content=user_message)
    ])

    return json.loads(response.content)


# 1. 接收用户消息
user_message = "我现在叫小王，不喜欢徒步了，最近喜欢游泳。"

# 2. 自动提取记忆
operations = extract_memory_operations(user_message)

# 3. 更新并持久化
memory = apply_memory_operations(operations)

print("记忆操作：", operations)
print("更新后的记忆：", memory)

# 4. 将最新记忆提供给 Agent
messages = [
    SystemMessage(content=f"""
你是一个个人助理。
以下是已经保存的用户信息：

{json.dumps(memory, ensure_ascii=False)}

回答问题时可以参考这些信息。
如果没有相关信息，不要编造。
"""),
    HumanMessage(content="我是谁？我喜欢什么运动？")
]

response = llm.invoke(messages)

print("\nAgent 回答：")
print(response.content)

# uv run pytest tests/react/test_memory_operation.py -v
