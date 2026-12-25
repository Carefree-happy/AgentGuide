
import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm import llm
from app.memory.vector_store import search_memory


def answer_with_memory(question: str) -> str:
    """检索相关记忆，并交给 LLM 回答。"""

    # 1. 根据用户问题自动检索相关记忆
    memories = search_memory(question, top_k=3)

    print("\n检索到的记忆：")
    for item in memories:
        print(f"{item['score']:.4f} | {item['text']}")

    # 2. 将检索结果注入模型上下文
    memory_context = json.dumps(
        memories,
        ensure_ascii=False,
        indent=2,
    )

    messages = [
        SystemMessage(content=f"""
你是一个个人助理。

以下是从用户长期记忆中检索到的信息：
{memory_context}

请根据相关记忆回答用户问题。
如果记忆中没有相关信息，请明确说明不知道，不要编造。
"""),
        HumanMessage(content=question),
    ]

    # 3. 调用模型生成回答
    response = llm.invoke(messages)

    return response.content



question = "我之前想学习什么水果？"

print("用户问题：", question)

answer = answer_with_memory(question)

print("\nAgent 最终回答：")
print(answer)

# uv run pytest tests/react/test_vector_agent.py -v