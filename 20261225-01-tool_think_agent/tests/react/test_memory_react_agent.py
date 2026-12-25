
import json

from langchain_core.tools import tool
from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from app.llm import llm
from app.memory.vector_store import (
    hybrid_search_memory,
    rerank_memories,
)


@tool
def search_personal_memory(question: str) -> str:
    """查询用户过去分享的个人信息、兴趣、学习目标和历史偏好。"""

    memories = hybrid_search_memory(question, top_k=3)

    memories = rerank_memories(
        question,
        memories,
        min_relevance=3,
    )

    return json.dumps(
        memories,
        ensure_ascii=False,
    )


tools = [search_personal_memory]

tool_map = {
    item.name: item
    for item in tools
}

agent = llm.bind_tools(tools)


def run_agent(question: str, max_steps: int = 5) -> str:

    messages = [
        SystemMessage(content="""
你是一个个人助理。

当用户询问过去分享的个人信息、兴趣、
学习目标或历史偏好时，必须调用
search_personal_memory 查询记忆。

只能根据检索到的记忆回答。
如果没有找到相关记忆，明确说明不知道。
不能编造用户的个人信息。
"""),
        HumanMessage(content=question),
    ]

    for step in range(max_steps):

        response = agent.invoke(messages)

        messages.append(response)

        if not response.tool_calls:
            return response.content

        for call in response.tool_calls:

            print(f"\n调用工具：{call['name']}")
            print(f"工具参数：{call['args']}")

            result = tool_map[call["name"]].invoke(
                call["args"]
            )

            print(f"工具结果：{result}")

            messages.append(
                ToolMessage(
                    content=result,
                    tool_call_id=call["id"],
                )
            )

    return "Agent 达到最大执行轮数，未能完成任务。"

question = "我之前想学习什么人工智能技术？"
# question = "我最喜欢吃什么水果？"

print(f"用户问题：{question}")

answer = run_agent(question)

print(f"\nAgent 最终回答：{answer}")

# uv run pytest tests/react/test_memory_react_agent.py -v
