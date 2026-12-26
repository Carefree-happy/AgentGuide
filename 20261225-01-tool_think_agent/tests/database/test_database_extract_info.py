
from pydantic import ValidationError

from app.llm import llm
from app.schemas.user import UserInfo, UserList
from app.agent import run_agent
from app.tools.weather import get_weather, recommend_activity
from app.tools.database import query_database
from app.tools.api import get_post

tools = [get_weather, recommend_activity, query_database, get_post]

# 将 Pydantic Schema 绑定给 LLM
structured_llm = llm.with_structured_output(UserInfo)
structured_list_llm = llm.with_structured_output(UserList)

def extract_user_info(text: str) -> UserInfo:
    """从自然语言中提取用户信息。"""
    prompt = f"""
    请从下面的文本中提取用户信息。

    规则：
    1. 不允许猜测没有提供的信息。
    2. 年龄没有提供时返回 null。
    3. 兴趣爱好没有提供时返回空列表。

    原始文本：
    {text}
    """
    try:
        return structured_llm.invoke(prompt)

    except ValidationError as e:
        print(f"数据校验失败：{e}")
        return None

    except Exception as e:
        print(f"结构化提取失败：{e}")
        return None


def extract_users(text: str) -> UserList | None:
    prompt = f"""
    请从下面的文本中提取所有用户的信息。

    严格遵守以下规则：
    1. 必须提取每一个用户，不允许遗漏。
    2. 每出现一个不同姓名，就必须生成一条用户记录。
    3. 输出用户数量必须与原文中的用户数量一致。
    4. 按照原文出现的顺序输出。
    5. 必须提取原文明确提供的信息。
    6. 没有提供年龄时返回 null。
    7. 没有提供城市时返回 null。
    8. 没有提供兴趣爱好时返回空列表。
    9. 不允许编造信息。

    原始文本：
    {text}
    """

    try:
        return structured_list_llm.invoke(prompt)
    except Exception as e:
        print(f"批量提取失败：{e}")
        return None


text = """
张三今年25岁，喜欢徒步和骑行。
李四今年30岁，在北京工作。
王五在深圳工作，平时喜欢跑步和打篮球。
张六今年25岁，在上海工作，喜欢徒步和骑行。
李七今年30岁，在北京工作，喜欢游泳。
王八在深圳工作，平时喜欢跑步和打篮球。
"""

result = extract_users(text)

if result:
    print("批量提取结果：")
    print(result.model_dump_json(indent=4))

    print("\n用户列表：")
    for user in result.users:
        print(
            f"姓名：{user.name}，"
            f"年龄：{user.age}，"
            f"城市：{user.city}，"
            f"爱好：{user.hobbies}"
        )

# PYTHONPATH=. uv run python tests/database/test_database_extract_info.py