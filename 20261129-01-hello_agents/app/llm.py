import os
from dotenv import load_dotenv
from typing import List
from langchain_core.embeddings import Embeddings
from pydantic import BaseModel, Field
from zhipuai import ZhipuAI

from app.settings import get_llm_config, settings

# --- 1. 配置LLM客户端 ---
# 请根据您使用的服务，将这里替换成对应的凭证和地址
clientConfig = get_llm_config("qiniu")
LLMS_KEY = clientConfig.key.get_secret_value()
BASE_URL = clientConfig.base_url
MODEL_ID = clientConfig.model_id
TAVILY_API_KEY=settings.TAVILY_API_KEY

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

# 导出给main.py使用
__all__ = ["model"]
