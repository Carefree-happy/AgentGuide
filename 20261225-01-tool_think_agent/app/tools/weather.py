
from langchain_core.tools import tool


@tool
def get_weather(city: str) -> str:
    """查询指定城市的天气。"""
    return f"{city} 当前天气：晴天，温度 30℃"


@tool
def recommend_activity(weather: str) -> str:
    """根据天气情况推荐适合的户外活动。"""
    if "晴天" in weather:
        return "适合户外徒步、骑行和公园散步。"

    return "建议选择室内活动。"
