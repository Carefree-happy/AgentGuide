
from langchain_ollama import ChatOllama

# 当前使用已经下载的模型
MODEL_NAME = "qwen2.5:7b"

# Mac 宿主机访问 Docker Ollama 映射端口
OLLAMA_BASE_URL = "http://localhost:11434"

llm = ChatOllama(
    model=MODEL_NAME,
    base_url=OLLAMA_BASE_URL,
    temperature=0,
    num_predict=4096,
    validate_model_on_init=True,
)
