import requests

from app.util.config.settings import settings

def embedding_batch(text_list: list[str]) -> list[list[float]]:
    resp = requests.post(settings.OLLAMA_EMBED_URL, json={
        "model": settings.EMBED_MODEL,
        "input": text_list
    })
    resp.raise_for_status()
    return resp.json()["embeddings"]