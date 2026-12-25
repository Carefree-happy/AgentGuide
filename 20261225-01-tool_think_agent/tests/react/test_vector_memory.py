
from app.memory.vector_store import add_memory, search_memory


memories = [
    "我想学习 Agent 和 RAG",
    "我希望掌握大模型应用开发",
    "我喜欢徒步和骑行",
    "上海今天的天气很好",
]

for text in memories:
    add_memory(text)

print("记忆保存完成！")


# 2. 检索相关记忆
query = "我想学习什么人工智能技术？"

results = search_memory(query, top_k=3)

print(f"\n查询问题：{query}")
print("\n检索结果：")

for item in results:
    print(
        f"相似度：{item['score']:.4f} | "
        f"{item['text']}"
    )


# uv run pytest tests/react/test_vector_memory.py -v