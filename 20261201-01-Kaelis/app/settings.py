from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Literal, Optional
from functools import lru_cache

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# -------- 路径 --------
BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

# ===================== 【唯一通用配置模型，没有一堆子类】 =====================
class LlmProviderConfig(BaseModel):
    model_id: str
    base_url: str
    timeout: int = 60
    key: SecretStr = Field(..., description="密钥，.get_secret_value()取明文")

class EmbeddingProviderConfig(BaseModel):
    model_id: str
    base_url: str
    key: SecretStr = Field(..., description="密钥，.get_secret_value()取明文")

class AppConfig(BaseModel):
    default_llm: str
    default_embedding: str

class RootConfig(BaseModel):
    app: AppConfig
    llm_providers: Dict[str, LlmProviderConfig]
    embedding_providers: Dict[str, EmbeddingProviderConfig]

# -------- yaml overlay 合并逻辑（保留你原来的分层patch） --------
def merge_dict(base: Dict[str, Any], patch: Dict[str, Any]) -> Dict[str, Any]:
    out = base.copy()
    for k, v in patch.items():
        if isinstance(v, dict) and k in out and isinstance(out[k], dict):
            out[k] = merge_dict(out[k], v)
        else:
            out[k] = v
    return out

def load_yaml_with_patch() -> Dict[str, Any]:
    base_path = BASE_DIR / "config.yaml"
    patch_path = BASE_DIR / "config.patch.yaml"

    if not base_path.exists():
        raise RuntimeError(f"基础配置不存在：{base_path}")

    with open(base_path, "r", encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    if patch_path.exists():
        with open(patch_path, "r", encoding="utf-8") as f:
            patch_raw = yaml.safe_load(f) or {}
        raw = merge_dict(raw, patch_raw)
    return raw

# -------- 自动注入密钥：根据provider名称去.env拿 {NAME}_API_KEY --------
def inject_provider_keys(raw: dict) -> dict:
    # LLM
    llm_providers = raw.get("llm_providers", {})
    for provider_name, conf in llm_providers.items():
        env_key = f"{provider_name.upper()}_API_KEY"
        val = os.getenv(env_key)
        if not val:
            raise RuntimeError(f"provider [{provider_name}] 缺失环境变量 {env_key}")
        conf["key"] = val

    # Embedding
    emb_providers = raw.get("embedding_providers", {})
    for provider_name, conf in emb_providers.items():
        env_key = f"{provider_name.upper()}_API_KEY"
        val = os.getenv(env_key)
        if not val:
            raise RuntimeError(f"embedding provider [{provider_name}] 缺失环境变量 {env_key}")
        conf["key"] = val
    return raw

# -------- 根配置单例（只加载一次yaml+patch+注入env） --------
@lru_cache(maxsize=4)
def get_root_config() -> RootConfig:
    raw = load_yaml_with_patch()
    raw = inject_provider_keys(raw)
    return RootConfig(**raw)

# -------- 懒加载缓存池：provider name -> 配置实例（单例缓存） --------
_llm_config_pool: Dict[str, LlmProviderConfig] = {}
_emb_config_pool: Dict[str, EmbeddingProviderConfig] = {}

# -------- 对外工厂函数（你要的入口） --------
LLMProviderLiteral = Literal["qiniu", "deepseek", "minimax"]
EmbProviderLiteral = Literal["zhipu"]

def get_llm_config(provider_name: Optional[LLMProviderLiteral | str] = None) -> LlmProviderConfig:
    """
    传入 qiniu / deepseek / minimax
    1. 取默认值
    2. 校验yaml里是否存在该provider
    3. 懒加载，缓存单例配置对象
    """
    cfg_root = get_root_config()
    name = provider_name or cfg_root.app.default_llm

    if name not in cfg_root.llm_providers:
        raise RuntimeError(f"LLM provider [{name}] 不存在，可选：{list(cfg_root.llm_providers.keys())}")

    if name not in _llm_config_pool:
        # 直接取出yaml里组装好的配置（key已经从env注入完成）
        _llm_config_pool[name] = cfg_root.llm_providers[name]

    return _llm_config_pool[name]

def get_embedding_config(provider_name: Optional[EmbProviderLiteral | str] = None) -> EmbeddingProviderConfig:
    cfg_root = get_root_config()
    name = provider_name or cfg_root.app.default_embedding

    if name not in cfg_root.embedding_providers:
        raise RuntimeError(f"Embedding provider [{name}] 不存在，可选：{list(cfg_root.embedding_providers.keys())}")

    if name not in _emb_config_pool:
        _emb_config_pool[name] = cfg_root.embedding_providers[name]

    return _emb_config_pool[name]

# -------- 全局Settings，其他杂项配置 --------
class Settings(BaseSettings):
    VECTOR_STORE_PATH: str = "/app/vector_store/index.faiss"
    TAVILY_API_KEY: str
    FIRECRAWL_API_KEY: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

__all__ = [
    "settings", 
    "get_llm_config", 
    "get_embedding_config"
]