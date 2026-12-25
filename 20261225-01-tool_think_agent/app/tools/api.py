
import requests
from langchain_core.tools import tool


@tool
def get_post(post_id: int) -> str:
    """根据文章 ID 查询文章标题和内容。"""

    url = f"https://jsonplaceholder.typicode.com/posts/{post_id}"

    response = requests.get(url, timeout=10)
    response.raise_for_status()

    data = response.json()

    return (
        f"文章标题：{data['title']}\n"
        f"文章内容：{data['body']}"
    )
