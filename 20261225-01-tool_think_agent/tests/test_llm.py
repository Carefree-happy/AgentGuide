from app.llm import llm

response = llm.invoke(
    "请解释什么是 ReAct Agent，并举一个天气查询的例子。"
)

print(response.content)

# uv run pytest tests/test_llm.py -v
