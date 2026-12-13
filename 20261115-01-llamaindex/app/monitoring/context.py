
from contextvars import ContextVar, Token

from app.monitoring.metrics import RagMetrics


# 每个请求独立持有自己的 Metrics
_rag_metrics_context: ContextVar[RagMetrics | None] = ContextVar(
    "rag_metrics_context",
    default=None,
)


def set_metrics(metrics: RagMetrics) -> Token:
    """设置当前请求的 Metrics。"""
    return _rag_metrics_context.set(metrics)


def get_metrics() -> RagMetrics | None:
    """获取当前请求的 Metrics。"""
    return _rag_metrics_context.get()


def reset_metrics(token: Token) -> None:
    """恢复之前的上下文，避免请求之间相互污染。"""
    _rag_metrics_context.reset(token)
