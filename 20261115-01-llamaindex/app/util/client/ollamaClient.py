import time
import requests
from app.util.client.qdrantClient import search_context

def ask_rag(question: str, OLLAMA_CHAT_URL, LLM_MODEL):
    context_items = search_context(question)

    context_text = "\n\n".join([
        f"【来源】{c.get('source')} 页{c.get('page')}\n{c['text']}"
        for c in context_items
    ])

    prompt = f"""
你是文档问答助手，只根据下面给的上下文回答。
上下文：
{context_text}

用户问题：{question}
如果上下文没有答案，直接说不知道，不要编造。
"""

    t0 = time.time()

    resp = requests.post(
        OLLAMA_CHAT_URL,
        json={
            "model": LLM_MODEL,
            "prompt": prompt,
            "stream": False,
            "keep_alive": "10m",
            "options": {
                "temperature": 0,
                "num_predict": 256
            }
        },
        timeout=600
    )

    resp.raise_for_status()
    data = resp.json()

    t1 = time.time()

    print("\n========== Ollama 性能报告 ==========")
    print(f"总耗时：{(t1-t0):.2f}s")
    print(f"模型加载：{data['load_duration']/1e9:.2f}s")
    print(f"Prompt 处理：{data['prompt_eval_duration']/1e9:.2f}s")
    print(f"生成耗时：{data['eval_duration']/1e9:.2f}s")
    print(f"输入 Token：{data['prompt_eval_count']}")
    print(f"输出 Token：{data['eval_count']}")

    eval_duration = data["eval_duration"]

    if eval_duration:
        speed = data["eval_count"] / (eval_duration / 1e9)
        print(f"生成速度：{speed:.2f} tokens/s")

    print("====================================\n")

    return data["response"]