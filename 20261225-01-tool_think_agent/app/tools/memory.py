
import json

from langchain_core.tools import tool

from app.memory.vector_store import (hybrid_search_memory, rerank_memories,)


@tool
def search_personal_memory(question: str) -> str:
    """查询用户过去分享的个人信息、兴趣、学习目标和历史偏好。"""

    memories = hybrid_search_memory(
        question,
        top_k=3,
    )

    memories = rerank_memories(
        question,
        memories,
        min_relevance=3,
    )

    return json.dumps(
        memories,
        ensure_ascii=False,
    )
