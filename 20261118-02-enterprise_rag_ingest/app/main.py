# main.py / 其他业务文件
from app.settings import get_root_config


"""打印合并之后完整配置，用来调试"""
cfg = get_root_config()
print("===== App Config =====")
print(f"default_llm: {cfg.app.default_llm}")
print(f"default_embedding: {cfg.app.default_embedding}")

def mask_key(k: str) -> str:
    if not k:
        return "(empty)"
    if len(k) <= 8:
        return "*" * len(k)
    return k[:4] + "****" + k[-4:]

print("\n===== LLM Providers =====")
for name, p in cfg.llm_providers.items():
    print(f"[{name}]")
    print(f"  type: {p.type}")
    print(f"  model_id: {p.model_id}")
    print(f"  base_url: {p.base_url}")
    print(f"  timeout: {p.timeout}")
    print(f"  key: {p.key}")

print("\n===== Embedding Providers =====")
for name, p in cfg.embedding_providers.items():
    print(f"[{name}]")
    print(f"  type: {p.type}")
    print(f"  model_id: {p.model_id}")
    print(f"  key: {p.key}")