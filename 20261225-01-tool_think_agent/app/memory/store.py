
import json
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
