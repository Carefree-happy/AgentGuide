
import json

from langchain_core.messages import HumanMessage, SystemMessage
from app.llm import llm
from app.memory.store import search_memory


def extract_search_keyword(question: str) -> str:
    response = llm.invoke([
        SystemMessage(content="""
根据用户问题，提取一个用于搜索用户记忆的关键词。

只返回关键词，不要解释。
"""),
        HumanMessage(content=question)
    ])

    return response.content.strip()


question = "我之前说过想学习什么技术？"

# 1. 模型提取检索关键词
keyword = extract_search_keyword(question)
print("检索关键词：", keyword)

# 2. 从 Memory 中检索
relevant_memory = search_memory(keyword)
print("检索结果：", relevant_memory)

# 3. 将检索结果交给模型
messages = [
    SystemMessage(content=f"""
以下是从用户长期记忆中检索到的信息：

{json.dumps(relevant_memory, ensure_ascii=False)}

请根据这些信息回答问题。
如果没有相关信息，明确说明不知道，不要编造。
"""),
    HumanMessage(content=question)
]

response = llm.invoke(messages)

print("\nAgent 回答：")
print(response.content)

# 能根据关键字检索，但是没有结果
# uv run pytest tests/react/test_memory_keyword.py -v