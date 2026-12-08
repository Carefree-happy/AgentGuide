import time

from llama_index.llms.openai_like import OpenAILike

from app.util.client.qdrantClient import search_context, compress_context
from app.util.config.settings import settings
from app.util.agents.llm_retry import call_with_retry, get_retry_after


def ask_rag(question: str) -> str:
    # 1. 检索知识库
    context_items = search_context(question, settings.COLLECTION_NAME)

    # context_text = "\n\n".join([
    #     f"【来源】{c.get('source')} 页{c.get('page')}\n{c['text']}"
    #     for c in context_items
    # ])

    context_text = compress_context(context_items)

    # 2. 构建 Prompt
    # prompt = f"""
    #     # 你是一个严格依据检索资料回答问题的助手。

    #     # 请根据下面的资料回答问题。

    #     # 要求：
    #     # 1. 只使用资料中明确提供的信息。
    #     # 2. 不要猜测，不要补充资料中没有的情节。
    #     # 3. 如果资料不足以回答，直接回答：不知道。
    #     # 4. 只输出简洁的最终答案，不输出分析过程。
    #     # 5. 不要重复问题。

    #     # 参考资料：
    #     # {context_text}

    #     # 问题：
    #     # {question}

    #     # 最终答案：
    #     """

    # prompt = f"""
    # 仅根据资料回答，不得推测或补充。资料不足时回答“不知道”。
    # 简洁作答，不复述问题。

    # 资料：
    # {context_text}

    # 问题：{question}

    # 答案：
    # """

    prompt = f"""
    Use only the context. Do not speculate.
    If insufficient, say "I don't know".
    Answer concisely.

    Context:
    {context_text}

    Question: {question}

    Answer:
    """

    # 3. 初始化 LLM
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

    # 4. 调用模型
    t0 = time.time()

    response = call_with_retry(
        llm.complete,
        prompt,
        max_retries=5,
        base_delay=1,
        max_delay=30,
    )

    t1 = time.time()

    # 5. 性能报告
    print("\n========== LLM 性能报告 ==========")
    print(f"总耗时：{t1 - t0:.2f}s")
    print("\n========== LLM 原始响应诊断 ==========")

    print("Response 类型：", type(response))
    print("Response 内容：", repr(response))

    print("Text：", repr(response.text))
    print("Raw：", repr(response.raw))
    print("Additional kwargs：", repr(response.additional_kwargs))

    if not response.text.strip():
        raise ValueError("LLM 返回了空回答")
    return response.text.strip()
