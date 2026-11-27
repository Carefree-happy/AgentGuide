import os
from dotenv import load_dotenv
from typing import List
from langchain_core.embeddings import Embeddings
from pydantic import BaseModel, Field
from zhipuai import ZhipuAI

from app.settings import get_root_config

load_dotenv()
cfg = get_root_config()

print("===== App Config =====")
print(f"default_llm: {cfg.app.default_llm}")
print(f"default_embedding: {cfg.app.default_embedding}")

# ---------------- LLM 初始化（修复循环作用域问题，取 default_llm） ----------------
print("\n===== LLM Providers =====")
# 找到默认llm配置
llm_cfg = cfg.llm_providers[cfg.app.default_llm]
MODEL_ID = llm_cfg.model_id
BASE_URL = llm_cfg.base_url
LLMS_KEY = llm_cfg.key.get_secret_value()

from langchain.chat_models import init_chat_model
model = init_chat_model(
    MODEL_ID,
    model_provider="openai",
    temperature=0,
    timeout=120,
    max_tokens=2048,
    base_url=BASE_URL,
    api_key=LLMS_KEY,
)

# ---------------- Embedding 适配器（补齐 get_general_text_embedding + 分批） ----------------
print("\n===== Embedding Providers =====")
emb_cfg = cfg.embedding_providers[cfg.app.default_embedding]
EMBEDDING_KEY = emb_cfg.key.get_secret_value()


class ZhipuEmbeddingAdapter(Embeddings, BaseModel):
    """适配 LangChain 1.x 的智谱 Embedding，兼容 embedding-3"""
    model_config = {"arbitrary_types_allowed": True}
    api_key: str
    model: str = "embedding-3"
    dimensions: int = 1024
    timeout: int = 60
    client: ZhipuAI = Field(None, exclude=True)
    _batch_limit: int = 20  # 智谱embedding单次最大20条

    def model_post_init(self, __context):
        self.client = ZhipuAI(api_key=self.api_key, timeout=self.timeout)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        all_embeds = []
        for start in range(0, len(texts), self._batch_limit):
            batch = texts[start:start + self._batch_limit]
            resp = self.client.embeddings.create(
                model=self.model,
                input=batch,
                dimensions=self.dimensions
            )
            all_embeds.extend([item.embedding for item in resp.data])
        return all_embeds

    def embed_query(self, text: str) -> List[float]:
        resp = self.client.embeddings.create(
            model=self.model,
            input=[text],
            dimensions=self.dimensions
        )
        return resp.data[0].embedding

    # 给你main调试用的单条接口，和你原来逻辑对齐
    def get_general_text_embedding(self, text: str) -> List[float]:
        return self.embed_query(text)


embedding = ZhipuEmbeddingAdapter(
    model="embedding-3",
    api_key=EMBEDDING_KEY,
    dimensions=1024,
    timeout=60
)

# 导出给main.py使用
__all__ = ["model", "embedding"]
