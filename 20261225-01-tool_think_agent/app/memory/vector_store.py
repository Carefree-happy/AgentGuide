
import json
from pathlib import Path

import numpy as np

from app.embedding.bge import embed_text


MEMORY_FILE = Path(__file__).resolve().parent / "vector_memory.json"


def load_vectors() -> list[dict]:
    """读取持久化的向量记忆。"""
    if not MEMORY_FILE.exists():
        return []

    with MEMORY_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_vectors(memories: list[dict]) -> None:
    """保存向量记忆。"""
    with MEMORY_FILE.open("w", encoding="utf-8") as file:
        json.dump(memories, file, ensure_ascii=False, indent=4)


def add_memory(text: str) -> None:
    """将文本转换成向量并保存。"""
    memories = load_vectors()

    # 避免重复保存相同文本
    if any(item["text"] == text for item in memories):
        return

    vector = embed_text(text)

    memories.append({
        "text": text,
        "vector": vector.tolist(),
    })

    save_vectors(memories)


def cosine_similarity(
    vector_a: np.ndarray,
    vector_b: np.ndarray,
) -> float:
    """计算余弦相似度。"""
    norm_a = np.linalg.norm(vector_a)
    norm_b = np.linalg.norm(vector_b)

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return float(
        np.dot(vector_a, vector_b) / (norm_a * norm_b)
    )


def search_memory(query: str, top_k: int = 3, min_score: float = 0.57) -> list[dict]:
    """根据语义相似度检索记忆。"""
    memories = load_vectors()

    if not memories:
        return []

    query_vector = embed_text(query)

    results = []

    for item in memories:
        memory_vector = np.array(
            item["vector"],
            dtype=np.float32,
        )

        score = cosine_similarity(query_vector, memory_vector)

        if score >= min_score:
            results.append({
                "text": item["text"],
                "score": score,
            })

    results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    return results[:top_k]


import re


def extract_keywords(text: str) -> set[str]:
    """提取中文双字词和英文单词。"""
    keywords = set()

    # 提取英文单词
    english_words = re.findall(r"[a-zA-Z0-9]+", text.lower())
    keywords.update(english_words)

    # 提取连续中文字符
    chinese_parts = re.findall(r"[\u4e00-\u9fff]+", text)

    for part in chinese_parts:
        if len(part) == 1:
            keywords.add(part)
        else:
            # 使用相邻两个汉字组成关键词
            for i in range(len(part) - 1):
                keywords.add(part[i:i + 2])

    return keywords


def hybrid_search_memory(
    query: str,
    top_k: int = 3,
) -> list[dict]:
    """向量检索 + 关键词检索，使用 RRF 融合排名。"""

    memories = load_vectors()

    if not memories:
        return []

    # 1. 向量检索
    query_vector = embed_text(query)

    vector_results = []

    for item in memories:
        memory_vector = np.array(
            item["vector"],
            dtype=np.float32,
        )

        score = cosine_similarity(query_vector, memory_vector)

        vector_results.append({
            "text": item["text"],
            "vector_score": score,
        })

    vector_results.sort(
        key=lambda item: item["vector_score"],
        reverse=True,
    )

    # 2. 关键词检索
    query_keywords = extract_keywords(query)

    keyword_results = []

    for item in memories:
        memory_keywords = extract_keywords(item["text"])

        matched = query_keywords & memory_keywords

        if matched:
            keyword_results.append({
                "text": item["text"],
                "keyword_score": len(matched) / len(query_keywords),
            })

    keyword_results.sort(
        key=lambda item: item["keyword_score"],
        reverse=True,
    )

    # 3. RRF 融合排名
    rrf_k = 60
    fused = {}

    for rank, item in enumerate(vector_results, start=1):
        text = item["text"]

        fused[text] = {
            "text": text,
            "vector_score": item["vector_score"],
            "keyword_score": 0.0,
            "hybrid_score": 1 / (rrf_k + rank),
        }

    for rank, item in enumerate(keyword_results, start=1):
        text = item["text"]

        fused[text]["keyword_score"] = item["keyword_score"]
        fused[text]["hybrid_score"] += 1 / (rrf_k + rank)

    results = sorted(
        fused.values(),
        key=lambda item: item["hybrid_score"],
        reverse=True,
    )

    return results[:top_k]

from langchain_core.messages import HumanMessage, SystemMessage
from app.llm import llm


def rerank_memories(
    query: str,
    memories: list[dict],
    min_relevance: int = 3,
) -> list[dict]:

    if not memories:
        return []

    candidates = [
        {
            "id": i,
            "text": item["text"],
        }
        for i, item in enumerate(memories)
    ]

    messages = [
        SystemMessage(content="""
你是一个记忆相关性评估器。

判断每条记忆是否与用户问题直接相关。

评分标准：
5：记忆直接包含问题的答案。
4：记忆与问题高度相关。
3：记忆可能提供有用信息。
2：只有部分词语或主题相似。
1：基本无关。
0：完全无关。

注意：
- 不能因为共享常见词语就判定相关。
- 不要根据常识推测用户的个人信息。
- 只返回 JSON，不要输出其他内容。

JSON 格式：
{
  "results": [
    {"id": 0, "score": 5}
  ]
}
"""),
        HumanMessage(content=f"""
用户问题：
{query}

候选记忆：
{json.dumps(candidates, ensure_ascii=False)}

请逐条评分。
""")
    ]

    response = llm.invoke(messages)

    try:
        data = json.loads(response.content)
    except json.JSONDecodeError:
        return []

    scores = {
        item["id"]: item["score"]
        for item in data.get("results", [])
        if isinstance(item.get("id"), int)
        and isinstance(item.get("score"), int)
    }

    results = []

    for i, item in enumerate(memories):
        score = scores.get(i, 0)

        if score >= min_relevance:
            results.append({
                **item,
                "relevance_score": score,
            })

    return sorted(
        results,
        key=lambda item: item["relevance_score"],
        reverse=True,
    )