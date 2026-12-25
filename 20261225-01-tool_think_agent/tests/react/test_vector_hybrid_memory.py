
from app.memory.vector_store import (
    hybrid_search_memory,
    rerank_memories,
)


memories = [
    "我想学习 Agent 和 RAG",
    "我希望掌握大模型应用开发",
    "我喜欢徒步和骑行",
    "上海今天的天气很好",
]

for text in memories:
    hybrid_search_memory(text)

print("记忆保存完成！")


# 2. 检索相关记忆
question = "我想学习什么人工智能技术？"

memories = hybrid_search_memory(question, top_k=3)

memories = rerank_memories(
    question,
    memories,
    min_relevance=3,
)

print("\nReranker 最终结果：")

for item in memories:
    print(
        f"相关性：{item['relevance_score']} | "
        f"{item['text']}"
    )

# 过滤了记忆，只保留相关性大于等于 3 的记忆

# uv run pytest tests/react/test_vector_hybrid_memory.py -v