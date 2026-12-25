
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
