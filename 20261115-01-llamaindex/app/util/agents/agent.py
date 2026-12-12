import time
from typing import Literal, Optional

from app.util.agents.llm import llm
from app.util.strategy.query import search_context, multi_query_search, hyde_search
from app.util.strategy.vector_retrieval import dense_search, bm25_search, hybrid_search
from app.util.strategy.query_rewriters import generate_hypothetical_document
from app.util.strategy.reranker import rerank_context
from app.util.config.settings import settings
from app.util.agents.llm_retry import call_with_retry
from app.util.utils.commom import inspect_results


RagStrategy = Literal["normal", "multi_query", "hyde"]

def ask_rag(
        question: str,
        strategy: Optional[RagStrategy] = "normal",
        retrieval_type: str = "hybrid",
        top_k: int = 20
    ) -> str:
    t0 = time.time()
    # 1.1 根据策略生成检索 Query
    if strategy == "normal":
        dense_query = question
        sparse_query = question

    elif strategy == "hyde":
        dense_query = generate_hypothetical_document(question, llm)
        sparse_query = question

    elif strategy == "multi_query":
        # Multi-Query 暂时保留原有检索逻辑
        context_items = multi_query_search(
            question, llm, settings.COLLECTION_NAME, top_k
        )
        dense_query = sparse_query = None

    else:
        raise ValueError(f"不支持的检索策略：{strategy}")
    print("检索策略: ",dense_query, sparse_query)
    # 1.2 选择检索方式
    if strategy != "multi_query":

        if retrieval_type == "dense":
            context_items = dense_search(
                dense_query,
                settings.COLLECTION_NAME,
                top_k
            )

        elif retrieval_type == "bm25":
            context_items = bm25_search(
                sparse_query,
                settings.COLLECTION_NAME,
                top_k
            )

        elif retrieval_type == "hybrid":
            context_items = hybrid_search(
                dense_query,
                sparse_query,
                settings.COLLECTION_NAME,
                top_k
            )

        else:
            raise ValueError(
                f"不支持的检索方式：{retrieval_type}"
            )

    print(context_items)

    inspect_results("检索知识库结果：", context_items)

    # 2.1 Reranker 重排
    context_items = rerank_context(
        question=question,  # 始终使用原始问题
        context_items=context_items,
        top_n=5
    )

    inspect_results("重排知识库结果：", context_items)
    # 2.2 生成真实检索上下文
    context_text = "\n\n".join([
            f"【来源】{c.get('source')} 页{c.get('page')}\n{c['text']}"
            for c in context_items
        ])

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
