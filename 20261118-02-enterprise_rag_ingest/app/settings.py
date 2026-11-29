from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional
from abc import ABC, abstractmethod
from functools import lru_cache

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings

# -------- 路径定义 --------
BASE_DIR = Path(__file__).parent.parent
load_dotenv(BASE_DIR / ".env", override=True)

# -------- 配置模型定义 --------
class LLMProviderConfig(BaseModel):
    type: str
    model_id: str
    base_url: str
    timeout: int = 60
    key: SecretStr = Field(..., description="密钥，打印自动掩码，调用.get_secret_value()拿明文")

class EmbeddingProviderConfig(BaseModel):
    type: str
    model_id: str
    base_url: str
    key: SecretStr = Field(..., description="密钥，打印自动掩码，调用.get_secret_value()拿明文")

class AppConfig(BaseModel):
    default_llm: str
    default_embedding: str

class RootConfig(BaseModel):
    app: AppConfig
    llm_providers: Dict[str, LLMProviderConfig]
    embedding_providers: Dict[str, EmbeddingProviderConfig]

# -------- yaml 合并工具（DSH overlay 分层逻辑） --------
def merge_dict(base: Dict[str, Any], patch: Dict[str, Any]) -> Dict[str, Any]:
    """递归合并，patch覆盖base，和DSH的overlay逻辑一致"""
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

def inject_provider_keys(raw: dict) -> dict:
    llm_prov = raw.get("llm_providers", {})
    for name, conf in llm_prov.items():
        env_name = f"{name.upper()}_API_KEY"
        val = os.getenv(env_name)
        if not val:
            raise RuntimeError(f"服务商 [{name}] 缺少环境变量：{env_name}")
        conf["key"] = val
    # embedding
    emb_prov = raw.get("embedding_providers", {})
    for name, conf in emb_prov.items():
        env_name = f"{name.upper()}_API_KEY"
        val = os.getenv(env_name)
        if not val:
            raise RuntimeError(f"Embedding服务商 [{name}] 缺少环境变量：{env_name}")
        conf["key"] = val
    return raw

# -------- 抽象接口（DSH Seam 思想，统一契约） --------
class BaseLLM(ABC):
    @abstractmethod
    def chat(self, prompt: str) -> str:
        ...

    @abstractmethod
    def stream_chat(self, prompt: str):
        ...

class BaseEmbedding(ABC):
    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        ...

# -------- LLM 实现类 --------
class DeepSeekLLM(BaseLLM):
    def __init__(self, cfg: LLMProviderConfig):
        self.cfg = cfg
        self.api_key = os.getenv("DEEPSEEK_API_KEY")
        if not self.api_key:
            raise RuntimeError("DEEPSEEK_API_KEY 环境变量未配置")

    def chat(self, prompt: str) -> str:
        return f"[DeepSeek] {prompt}"

    def stream_chat(self, prompt: str):
        yield f"[DeepSeek stream] {prompt}"

class QiniuLLM(BaseLLM):
    def __init__(self, cfg: LLMProviderConfig):
        self.cfg = cfg
        self.api_key = os.getenv("QINIU_API_KEY")
        if not self.api_key:
            raise RuntimeError("QINIU_API_KEY 环境变量未配置")

    def chat(self, prompt: str) -> str:
        return f"[Qiniu LLM] {prompt}"

    def stream_chat(self, prompt: str):
        yield f"[Qiniu stream] {prompt}"

class MiniMaxLLM(BaseLLM):
    def __init__(self, cfg: LLMProviderConfig):
        self.cfg = cfg
        self.api_key = os.getenv("MINIMAX_API_KEY")
        if not self.api_key:
            raise RuntimeError("MINIMAX_API_KEY 环境变量未配置")

    def chat(self, prompt: str) -> str:
        return f"[MiniMax LLM] {prompt}"

    def stream_chat(self, prompt: str):
        yield f"[MiniMax stream] {prompt}"

# -------- Embedding 实现类 --------
class ZhipuEmbedding(BaseEmbedding):
    def __init__(self, cfg: EmbeddingProviderConfig):
        self.cfg = cfg
        self.api_key = os.getenv("ZHIPU_API_KEY")
        if not self.api_key:
            raise RuntimeError("ZHIPU_API_KEY 环境变量未配置")

    def embed(self, texts: list[str]) -> list[list[float]]:
        # 这里后面替换成真实 embedding 请求
        return [[0.1] * 4 for _ in texts]

# -------- 双注册表：LLM 和 Embedding 彻底分开 --------
LLM_REGISTRY = {
    "deepseek": DeepSeekLLM,
    "qiniu": QiniuLLM,
    "minimax": MiniMaxLLM,
}

EMBEDDING_REGISTRY = {
    "zhipu": ZhipuEmbedding,
}

# -------- 顶层配置加载 + 单例 --------
@lru_cache(maxsize=1)
def get_root_config() -> RootConfig:
    raw = load_yaml_with_patch()
    raw = inject_provider_keys(raw)
    return RootConfig(**raw)

# -------- 业务工厂函数（对外用） --------
def get_llm(provider_name: Optional[str] = None) -> BaseLLM:
    cfg = get_root_config()
    name = provider_name or cfg.app.default_llm
    if name not in cfg.llm_providers:
        raise RuntimeError(f"LLM服务商 {name} 不存在，可用：{list(cfg.llm_providers.keys())}")
    p_cfg = cfg.llm_providers[name]
    cls = LLM_REGISTRY.get(p_cfg.type)
    if cls is None:
        raise RuntimeError(f"未注册的LLM类型：{p_cfg.type}")
    return cls(p_cfg)

def get_embedding(provider_name: Optional[str] = None) -> BaseEmbedding:
    cfg = get_root_config()
    name = provider_name or cfg.app.default_embedding
    if name not in cfg.embedding_providers:
        raise RuntimeError(f"Embedding服务商 {name} 不存在，可用：{list(cfg.embedding_providers.keys())}")
    p_cfg = cfg.embedding_providers[name]
    cls = EMBEDDING_REGISTRY.get(p_cfg.type)
    if cls is None:
        raise RuntimeError(f"未注册的Embedding类型：{p_cfg.type}")
    return cls(p_cfg)

class Settings(BaseSettings):
    VECTOR_STORE_PATH: str = "/app/vector_store/index.faiss"

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()