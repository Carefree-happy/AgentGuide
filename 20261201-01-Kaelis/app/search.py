from app.settings import settings

from firecrawl import Firecrawl
from pydantic import BaseModel
import os

class SearchItem(BaseModel):
    title: str
    url: str
    description: str


def search(query: str, limit: int = 5) -> list[SearchItem]:
    """
    Firecrawl 搜索函数，接收查询字符串，返回结构化搜索结果
    :param query: 搜索词
    :param limit: 返回条数
    :return: SearchItem 列表
    """
    api_key = settings.FIRECRAWL_API_KEY
    client = Firecrawl(api_key=api_key)
    resp = client.search(query=query, limit=limit)

    result_list = []
    for item in resp.web:
        result_list.append(SearchItem(
            title=item.title,
            url=item.url,
            description=item.description
        ))
    return result_list


# if __name__ == "__main__":
#     # 测试
#     res = search("faiss HNSW 和 IVFPQ 区别", limit=3)
#     for one in res:
#         print(f"【{one.title}】")
#         print(one.url)
#         print(one.description)
#         print("-" * 60)
