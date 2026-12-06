# test_create_agent.py
from pydantic import BaseModel
from langchain.agents import create_agent
from langchain_core.tools import tool

from app.model import model
# 公共工具
@tool
def add(a: int, b: int) -> int:
    """两个数字相加"""
    return a + b


# 结构化输出模型
class AnswerSchema(BaseModel):
    reasoning: str
    result: int


def test_case_1_none_response_format():
    """case1: response_format=None，自由输出，AgentState[Any]"""
    agent = create_agent(
        model=model,
        tools=[add],
        system_prompt="你是计算器助手",
        response_format=None,
    )
    res = agent.invoke({"messages": [("user", "3 + 5 等于多少")]})
    print("=== case1 None ===")
    print(res)


def test_case_2_raw_dict_response_format():
    """case2: 原始dict schema，弱类型字典输出"""
    schema_dict = {
        "type": "object",
        "properties": {
            "reasoning": {"type": "string"},
            "result": {"type": "integer"},
        },
        "required": ["reasoning", "result"],
    }
    agent = create_agent(
        model=model,
        tools=[add],
        system_prompt="输出严格遵守json结构",
        response_format=schema_dict,
    )
    res = agent.invoke({"messages": [("user", "7 + 2 等于多少")]})
    print("\n=== case2 raw dict ===")
    print(res)


def test_case_3_pydantic_typed():
    """case3: Pydantic模型，强类型，IDE补全+类型检查"""
    agent = create_agent(
        model=model,
        tools=[add],
        system_prompt="输出严格按照指定结构",
        response_format=AnswerSchema,
    )
    res = agent.invoke({"messages": [("user", "10 + 15 等于多少")]})
    print("\n=== case3 pydantic typed ===")
    print(res)


if __name__ == "__main__":
    test_case_1_none_response_format()
    test_case_2_raw_dict_response_format()
    test_case_3_pydantic_typed()
