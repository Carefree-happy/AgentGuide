from app.monitoring.decorators import monitor_time
from app.monitoring.metrics import RagMetrics
from app.monitoring.context import (
    get_metrics,
    set_metrics,
    reset_metrics,
)
from app.monitoring.decorators import (
    monitor_time,
    monitor_elapsed,
    monitor_result_count,
)
from app.monitoring.logger import log_metrics
from app.monitoring.decorators import monitor_time, monitor_elapsed
import time
import logging
from typing import Literal, Optional

from app.util.agents.llm import llm
from app.util.strategy.reranker import rerank_context
from app.util.config.settings import settings
from app.util.agents.llm_retry import call_with_retry
from app.util.utils.commom import inspect_results
from app.retrieval.query_retrieval_factory import get_query_retrieval


RagStrategy = Literal["normal", "multi_query", "hyde"]
RetrievalType = Literal["dense", "bm25", "hybrid"]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

@monitor_result_count(metric_path="context_count")
def _rerank_context(
    question: str,
    context_items: list,
    top_n: int = 5,
) -> list:
    """执行重排并统计最终上下文数量。"""

    return rerank_context(
        question=question,
        context_items=context_items,
        top_n=top_n,
    )


@monitor_time(metric_path="llm.answer_generation_ms")
def _generate_answer(prompt: str):
    """调用最终回答 LLM，统计包含重试等待的完整耗时。"""

    return call_with_retry(
        llm.complete,
        prompt,
        max_retries=5,
        base_delay=1,
        max_delay=30,
    )

def _ask_rag(
    question: str,
    strategy: Optional[RagStrategy] = "normal",
    retrieval_type: Optional[RetrievalType] = "dense",
    top_k: int = 20,
) -> str:
    t0 = time.time()
    # 1.1 根据策略生成检索 Query
    if strategy == "normal":
        retrieval_name = {
            "dense": "simple_dense",
            "bm25": "simple_bm25",
            "hybrid": "simple_hybrid",
        }.get(retrieval_type)

    elif strategy == "multi_query":
        retrieval_name = "multi_query"

    elif strategy == "hyde":
        retrieval_name = {
            "dense": "hyde",
            "hybrid": "hyde_hybrid",
        }.get(retrieval_type)

    else:
        raise ValueError(f"不支持的检索策略：{strategy}")

    if retrieval_name is None:
        raise ValueError(
            f"不支持的检索组合：strategy={strategy}, "
            f"retrieval_type={retrieval_type}"
        )

    # 2. 创建统一检索对象
    retrieval = get_query_retrieval(
        name=retrieval_name,
        collection_name=settings.COLLECTION_NAME,
        vector_store_name="qdrant",
    )

    # 3. 执行检索
    @monitor_elapsed(metric_path="retrieval_total_ms")
    def execute_retrieval():
        return retrieval.search(
            query=question,
            top_k=top_k,
        )

    results = execute_retrieval()

    # 4. 转换为原有 RAG 数据结构
    context_items = [
        {
            **result.metadata,
            "text": result.text,
            "_score": result.score,
            "_id": result.id,
        }
        for result in results
    ]
    print(context_items)

    inspect_results("检索知识库结果：", context_items)

    # 2.1 Reranker 重排
    context_items = _rerank_context(
        question=question,  # 始终使用原始问题
        context_items=context_items,
        top_n=5
    )

    inspect_results("重排知识库结果：", context_items)
    # 2.2 生成真实检索上下文
    context_text = "\n\n".join([f"【来源】{c.get('source')} 页{c.get('page')}\n{c['text']}" for c in context_items])
    print("检索上下文：", context_items)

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
    response = _generate_answer(prompt)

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

def ask_rag(
    question: str,
    strategy: Optional[RagStrategy] = "normal",
    retrieval_type: Optional[RetrievalType] = "dense",
    top_k: int = 20,
) -> str:
    """统一 RAG 入口，负责管理一次请求的监控生命周期。"""

    # 创建本次请求独立的监控对象
    metrics = RagMetrics(
        query_strategy="simple" if strategy == "normal" else strategy,
        retrieval_strategy=(
            "hybrid" if strategy == "multi_query" else retrieval_type
        ),
        vector_store="qdrant",
    )

    # 设置当前请求的监控上下文
    from time import perf_counter
    token = set_metrics(metrics)
    status = "success"
    start_time = perf_counter()

    try:
        return _ask_rag(
            question=question,
            strategy=strategy,
            retrieval_type=retrieval_type,
            top_k=top_k,
        )

    except Exception:
        status = "error"
        raise

    finally:
        metrics.total_ms = (perf_counter() - start_time) * 1000
        try:
            log_metrics(metrics, status=status)
        except Exception:
            # 监控日志失败不能影响业务结果
            import logging
            logging.getLogger(__name__).exception(
                "RAG 监控日志输出失败"
            )
        finally:
            # 无论业务成功、失败，都恢复之前的上下文
            reset_metrics(token)