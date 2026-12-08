from llama_index.llms.openai_like import OpenAILike
from app.util.config.settings import settings

llm = OpenAILike(
    model=settings.MODEL_ID,
    api_base=settings.BASE_URL,
    api_key=settings.API_KEY,
    is_chat_model=True,
    is_function_calling_model=True,
    context_window=8192,
    temperature=0,
    max_tokens=10000,
    timeout=600,
    # 关闭 SDK 自动重试，避免两层重试叠加
    max_retries=0,
)