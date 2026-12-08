import requests

OLLAMA_EMBED_URL = "http://localhost:11434/api/embed"
EMBED_MODEL = "bge-m3"

def embedding_batch(text_list: list[str]) -> list[list[float]]:
    resp = requests.post(OLLAMA_EMBED_URL, json={
        "model": EMBED_MODEL,
        "input": text_list
    })
    resp.raise_for_status()
    return resp.json()["embeddings"]