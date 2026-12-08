import time
from typing import Literal, Optional

from app.util.agents.llm import llm
from app.util.strategy.query import search_context, multi_query_search, hyde_search
from app.util.config.settings import settings
from app.util.agents.llm_retry import call_with_retry
from app.util.utils.commom import inspect_results

RagStrategy = Literal["normal", "multi_query", "hyde"]

def ask_rag(question: str, strategy: Optional[RagStrategy] = "normal", top_k: int = 5) -> str:
    t0 = time.time()
    # 1. 根据策略选择检索方式
    if strategy == "normal":
        context_items = search_context(
            question,
            settings.COLLECTION_NAME,
            top_k
        )

    elif strategy == "multi_query":
        context_items = multi_query_search(
            question,
            llm,
            settings.COLLECTION_NAME,
            top_k
        )

    elif strategy == "hyde":
        context_items = hyde_search(
            question,
            llm,
            settings.COLLECTION_NAME,
            top_k
        )

    else:
        raise ValueError(
            f"不支持的检索策略：{strategy}"
        )
    # 1. 检索知识库
    # context_items = search_context(question, settings.COLLECTION_NAME)

    inspect_results("检索知识库", context_items)
    # 2.1 生成真实检索上下文
    context_text = "\n\n".join([
            f"【来源】{c.get('source')} 页{c.get('page')}\n{c['text']}"
            for c in context_items
        ])

    # 2.2 生成压缩上下文
    # context_text = compress_context(context_items)

    # 3.1 构建标准 Prompt
    # prompt = f"""
    #     你是一个严格依据检索资料回答问题的助手。
    #     请根据下面的资料回答问题。
    #     要求：
    #     1. 只使用资料中明确提供的信息。
    #     2. 不要猜测，不要补充资料中没有的情节。
    #     3. 如果资料不足以回答，直接回答：不知道。
    #     4. 只输出简洁的最终答案，不输出分析过程。
    #     5. 不要重复问题。
    #     参考资料：
    #     {context_text}
    #     问题：
    #     {question}
    #     最终答案：
    #     """

    # 3.2 构建简单 Prompt
    # prompt = f"""
        # 仅根据资料回答，不得推测或补充。资料不足时回答“不知道”。
        # 简洁作答，不复述问题。
        # 资料：
        # {context_text}
        # 问题：{question}
        # 答案：
        # """

    # 3.3 构建英文 Prompt
    prompt = f"""
        Use only the context. Do not speculate.
        If insufficient, say "I don't know".
        Answer concisely.
        Context:
        {context_text}
        Question: {question}
        Answer:
        """

    # 4. 调用模型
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
