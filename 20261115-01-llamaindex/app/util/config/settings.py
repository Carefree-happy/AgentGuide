from __future__ import annotations

from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# -------- 全局Settings，其他杂项配置 ------------
LLM_MODEL = "QINIU"

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    # ========== question ==========
    QUESTION: str
    # ========== Agent 变量 ==========
    MODEL_ID: str
    BASE_URL: str
    API_KEY: str
    # ========== 配置 ==========
    FILE_PATH: str
    UNSTRUCTURED_URL: str
    OLLAMA_EMBED_URL: str
    OLLAMA_CHAT_URL: str
    QDRANT_URL: str
    COLLECTION_NAME: str
    EMBED_MODEL: str
    LLM_MODEL: str
    VECTOR_SIZE: int
    BATCH_SIZE: int
    CACHE_DIR: str

    CHUNK_VERSION: str
    CHUNK_SIZE: int
    EMBEDDING_MODEL_VERSION: str
    RETRIEVE_BATCH_SIZE: int
    EMBED_BATCH_SIZE: int
    UPSERT_BATCH_SIZE: int

    MILVUS_CLIENT_URL: str
    MILVUS_CLIENT_TOKEN: str
    MILVUS_CLIENT_COLLECTION_NAME: str

    MODEL_ID: str = Field(validation_alias=f"{LLM_MODEL}")
    BASE_URL: str = Field(validation_alias=f"{LLM_MODEL}_URL")
    API_KEY: str = Field(validation_alias=f"{LLM_MODEL}_API_KEY")
    # @property
    # def file_path(self) -> Path:
    #     return Path(self.FILE_PATH)

    # @property
    # def cache_dir(self) -> Path:
    #     p = Path(self.CACHE_DIR)
    #     p.mkdir(parents=True, exist_ok=True)
    #     return p


settings = Settings()

__all__ = [
    "settings"
]