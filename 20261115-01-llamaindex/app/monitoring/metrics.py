
from dataclasses import dataclass, field


@dataclass
class RetrievalMetrics:
    """检索阶段性能指标。"""

    # Dense Retrieval
    dense_embedding_ms: float = 0.0
    dense_search_ms: float = 0.0
    dense_total_ms: float = 0.0
    dense_call_count: int = 0

    # BM25 Retrieval
    bm25_search_ms: float = 0.0
    bm25_total_ms: float = 0.0
    bm25_call_count: int = 0

    # RRF Fusion
    rrf_fusion_ms: float = 0.0
    rrf_call_count: int = 0

    # 检索结果数量
    retrieval_result_count: int = 0


@dataclass
class QueryMetrics:
    """Query 改写性能指标。"""

    query_rewrite_ms: float = 0.0
    query_count: int = 0
    query_strategy: str = "simple"


@dataclass
class RerankerMetrics:
    """Reranker 性能指标。"""

    reranker_load_ms: float = 0.0
    reranker_predict_ms: float = 0.0

    input_count: int = 0
    output_count: int = 0


@dataclass
class LLMMetrics:
    """LLM 调用性能指标。"""

    query_rewrite_llm_ms: float = 0.0
    answer_generation_ms: float = 0.0

    # 所有 LLM 调用实际发生的重试次数之和
    retry_count: int = 0

    # 每次 LLM 调用分别发生的重试次数
    retry_counts: list[int] = field(default_factory=list)

    # LLM 调用次数
    call_count: int = 0

@dataclass
class RagMetrics:
    """一次完整 RAG 请求的性能指标。"""

    # 请求基本信息
    query_strategy: str = "simple"
    retrieval_strategy: str = "dense"
    vector_store: str = "qdrant"

    # 子阶段指标
    query: QueryMetrics = field(default_factory=QueryMetrics)
    retrieval: RetrievalMetrics = field(
        default_factory=RetrievalMetrics
    )
    reranker: RerankerMetrics = field(
        default_factory=RerankerMetrics
    )
    llm: LLMMetrics = field(default_factory=LLMMetrics)

    # 总耗时
    retrieval_total_ms: float = 0.0
    total_ms: float = 0.0

    # 最终上下文数量
    context_count: int = 0
