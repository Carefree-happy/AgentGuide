
import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm import llm
from app.memory.store import load_memory, update_memory


def extract_memory(user_message: str) -> dict:
    """让 LLM 从用户消息中提取明确的个人信息。"""

    response = llm.invoke([
        SystemMessage(content="""
你是一个记忆信息提取器。

从用户消息中提取明确表达的个人信息。
只提取用户明确说过的内容，不要猜测或推断。

只允许提取：
- name：用户姓名
- hobbies：用户明确表达的爱好列表

必须返回合法 JSON，不要输出 Markdown。

格式：
{
    "name": null,
    "hobbies": []
}

没有提取到的信息使用 null 或空数组。
"""),
        HumanMessage(content=user_message)
    ])

    return json.loads(response.content)


# 1. 接收用户消息
user_message = "我叫小明，我喜欢徒步，最近也开始喜欢骑行。"

# 2. 自动提取记忆
new_memory = extract_memory(user_message)
print("提取到的信息：", new_memory)

# 3. 更新并持久化
memory = update_memory(new_memory)
print("当前完整记忆：", memory)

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

# uv run pytest tests/react/test_memory_auto.py -v