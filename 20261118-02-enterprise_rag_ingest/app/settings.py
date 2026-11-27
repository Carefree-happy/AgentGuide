from pathlib import Path
from dotenv import load_dotenv
import os, sys
from typing import Dict
from pydantic import BaseModel, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path, override=True)

class LLMProviderConfig(BaseModel):
    model_id: str
    base_url: str
    api_key: str


class EmbeddingProviderConfig(BaseModel):
    api_key: str


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ACTIVE_LLM: str = "DEEPSEEK"
    ACTIVE_EMBEDDING: str = "ZHIPU"

    _llm_pool: Dict[str, LLMProviderConfig] = {}
    _emb_pool: Dict[str, EmbeddingProviderConfig] = {}

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._llm_pool = self._parse_provider("LLM__", LLMProviderConfig)
        self._emb_pool = self._parse_provider("EMB__", EmbeddingProviderConfig)

    def _parse_provider(self, prefix: str, schema_cls: type[BaseModel]) -> dict[str, BaseModel]:
        pool = {}
        raw = {}
        for key, val in os.environ.items():
            if not key.startswith(prefix):
                continue
            parts = key.split("__", 2)
            if len(parts) != 3:
                continue
            _, provider, field = parts
            if provider not in raw:
                raw[provider] = {}
            raw[provider][field.lower()] = val

        for name, cfg_dict in raw.items():
            try:
                pool[name] = schema_cls(**cfg_dict)
            except ValidationError as e:
                raise RuntimeError(f"服务商【{name}】配置校验失败：{e}") from e
        
        return pool

    @property
    def current_llm(self) -> LLMProviderConfig:
        cfg = self._llm_pool.get(self.ACTIVE_LLM)
        if cfg is None:
            available = list(self._llm_pool.keys())
            raise RuntimeError(f"激活的LLM服务商【{self.ACTIVE_LLM}】不存在，可用列表：{available}")
        return cfg

    @property
    def current_embedding(self) -> EmbeddingProviderConfig:
        cfg = self._emb_pool.get(self.ACTIVE_EMBEDDING)
        if cfg is None:
            available = list(self._emb_pool.keys())
            raise RuntimeError(f"激活的Embedding服务商【{self.ACTIVE_EMBEDDING}】不存在，可用列表：{available}")
        return cfg

    @property
    def MODEL_ID(self) -> str:
        return self.current_llm.model_id

    @property
    def BASE_URL(self) -> str:
        return self.current_llm.base_url

    @property
    def API_KEY(self) -> str:
        return self.current_llm.api_key

    @property
    def EMBEDDING_KEY(self) -> str:
        # 对外导出名字不变，内部读 api_key
        return self.current_embedding.api_key

_settings: Settings | None = None

def get_settings() -> Settings:
    global _settings
    if _settings is None:
        try:
            _settings = Settings()
        except Exception as e:
            print(f"\n❌ 配置加载失败：{e}")
            print("👉 排查方向：")
            print("   1. .env 文件是否存在，路径是否正确")
            print("   2. 是否存在 LLM__DEEPSEEK__MODEL_ID / LLM__DEEPSEEK__BASE_URL / LLM__DEEPSEEK__API_KEY")
            print("   3. ACTIVE_LLM 的名字和 .env 里服务商名字大小写完全一致\n")
            sys.exit(1)
    return _settings
