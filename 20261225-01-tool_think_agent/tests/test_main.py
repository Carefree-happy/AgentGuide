
from app.agent import run_agent


def test_weather_and_api():
    answer = run_agent(
        "查询上海天气，并查询 ID 为 999999 的文章。"
    )

    print("\n最终回答：")
    print(answer)


def test_personal_memory():
    answer = run_agent(
        "我之前想学习什么人工智能技术？"
    )

    print("\n最终回答：")
    print(answer)


def test_multiple_tools():
    answer = run_agent(
        "查询上海天气，并查询数据库中 users 表的用户姓名和年龄，"
        "再根据天气推荐适合的活动。"
    )

    print("\n最终回答：")
    print(answer)


if __name__ == "__main__":
    test_weather_and_api()
    test_personal_memory()
    test_multiple_tools()

# PYTHONPATH=. uv run pytest tests/test_main.py