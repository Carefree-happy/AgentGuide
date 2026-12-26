
from app.agent import run_agent
from app.schemas.user import UserInfo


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


def test_structured_output():
    answer = run_agent(
        question="""
        请从下面的信息中提取用户资料：
        张三今年25岁，居住在上海，喜欢徒步和骑行。
        """,
        tools=[],
        system_prompt="""
        你是一个信息提取助手。
        请准确提取用户提供的信息，不要编造。
        """,
        response_format=UserInfo,
    )

    print("\n结构化结果：")
    print(answer)

    assert isinstance(answer, UserInfo)
    assert answer.name == "张三"
    assert answer.age == 25
    assert answer.city == "上海"


def test_without_resilience():
    answer = run_agent(
        question="查询上海天气。",
        use_resilience=False,
    )

    print("\n关闭容错后的结果：")
    print(answer)


if __name__ == "__main__":
    test_weather_and_api()
    test_personal_memory()
    test_multiple_tools()
    test_structured_output()
    test_without_resilience()

# PYTHONPATH=. uv run pytest tests/test_main.py -v -s