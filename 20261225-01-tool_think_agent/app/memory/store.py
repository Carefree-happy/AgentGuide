
import json
import numpy as np
from pathlib import Path


MEMORY_FILE = Path(__file__).resolve().parent.parent / "memory/memory.json"


def save_memory(data: dict) -> None:
    """将记忆持久化到 JSON 文件。"""
    with MEMORY_FILE.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=4)


def load_memory() -> dict:
    """从 JSON 文件读取记忆。"""
    if not MEMORY_FILE.exists():
        return {}

    with MEMORY_FILE.open("r", encoding="utf-8") as file:
        return json.load(file)

def update_memory(new_data: dict) -> dict:
    """合并新记忆，保留已有记忆。"""
    memory = load_memory()

    # 更新姓名：只有提取到明确的新信息才更新
    if new_data.get("name"):
        memory["name"] = new_data["name"]

    # 更新爱好：合并而不是覆盖
    old_hobbies = memory.get("hobbies", [])

    # 兼容之前使用 hobby 字符串的 JSON 格式
    if not old_hobbies and memory.get("hobby"):
        old_hobbies = [memory.pop("hobby")]

    if isinstance(old_hobbies, str):
        old_hobbies = [old_hobbies]

    new_hobbies = new_data.get("hobbies", [])

    memory["hobbies"] = list(dict.fromkeys(
        old_hobbies + new_hobbies
    ))

    save_memory(memory)
    return memory


def apply_memory_operations(operations: dict) -> dict:
    memory = load_memory()

    # 修改或设置普通属性
    for key, value in operations.get("set", {}).items():
        if value is not None:
            memory[key] = value

    # 增加列表属性
    for key, values in operations.get("add", {}).items():
        current = memory.get(key, [])

        if not isinstance(current, list):
            current = [current]

        if isinstance(values, str):
            values = [values]

        memory[key] = list(dict.fromkeys(current + values))

    # 删除列表属性中的元素
    for key, values in operations.get("remove", {}).items():
        current = memory.get(key, [])

        if not isinstance(current, list):
            current = [current]

        if isinstance(values, str):
            values = [values]

        memory[key] = [
            item for item in current
            if item not in values
        ]

    save_memory(memory)
    return memory


def search_memory(keyword: str) -> dict:
    """根据关键词检索记忆。"""
    memory = load_memory()

    results = {}

    for key, value in memory.items():
        if keyword.lower() in key.lower():
            results[key] = value
            continue

        if isinstance(value, list):
            matched = [
                item for item in value
                if keyword.lower() in str(item).lower()
            ]

            if matched:
                results[key] = matched

        elif keyword.lower() in str(value).lower():
            results[key] = value

    return results


def cosine_similarity(
    vector_a: np.ndarray,
    vector_b: np.ndarray,
) -> float:
    """计算两个向量的余弦相似度。"""

    norm_a = np.linalg.norm(vector_a)
    norm_b = np.linalg.norm(vector_b)

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return float(
        np.dot(vector_a, vector_b) / (norm_a * norm_b)
    )
