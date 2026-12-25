
import requests
import numpy as np


OLLAMA_BASE_URL = "http://localhost:11434"
EMBEDDING_MODEL = "bge-m3:latest"


def embed_text(text: str) -> np.ndarray:
    """使用 BGE-M3 将文本转换为向量。"""

    response = requests.post(
        f"{OLLAMA_BASE_URL}/api/embed",
        json={
            "model": EMBEDDING_MODEL,
            "input": text,
        },
        timeout=60,
    )

    response.raise_for_status()

    data = response.json()

    return np.array(data["embeddings"][0], dtype=np.float32)
