from pathlib import Path
from sentence_transformers import CrossEncoder

from app.monitoring.decorators import monitor_time, monitor_counts

MODEL_NAME = "BAAI/bge-reranker-v2-m3"

MODEL_PATH = (
    Path(__file__).resolve().parents[3]
    / "cache"
    / "models"
    / "bge-reranker-v2-m3"
)

_reranker = None


@monitor_time(metric_path="reranker.reranker_load_ms")
def _load_reranker():
    """加载 Reranker 模型，并在首次加载后缓存。"""

    global _reranker

    if MODEL_PATH.exists():
        print(f"使用本地 Reranker 模型：{MODEL_PATH}")
        model_path = str(MODEL_PATH)
    else:
        print("首次加载，正在下载 Reranker 模型...")
        model_path = MODEL_NAME

    _reranker = CrossEncoder(
        model_path,
        max_length=512,
        device="cpu",
    )

    if not MODEL_PATH.exists():
        MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        _reranker.save(str(MODEL_PATH))
        print(f"模型已缓存：{MODEL_PATH}")

    return _reranker


def get_reranker():
    global _reranker

    if _reranker is None:
        return _load_reranker()

    return _reranker


@monitor_time(metric_path="reranker.reranker_predict_ms")
def _predict_reranker(model, pairs):
    """只统计模型 predict 的实际耗时。"""
    return model.predict(pairs)


@monitor_time(metric_path="reranker.reranker_predict_ms")
def _predict_reranker(model, pairs):
    """只统计模型 predict 的实际耗时。"""
    return model.predict(pairs)

@monitor_counts(
    input_count_path="reranker.input_count",
    result_count_path="reranker.output_count",
)
def rerank_context(
    question: str,
    context_items: list,
    top_n: int = 5
) -> list:
    if not context_items:
        return []

    model = get_reranker()

    pairs = [
        [question, item["text"]]
        for item in context_items
    ]

    scores = model.predict(pairs)

    ranked_items = [
        {
            **item,
            "_rerank_score": float(score)
        }
        for item, score in zip(context_items, scores)
    ]

    ranked_items.sort(
        key=lambda x: x["_rerank_score"],
        reverse=True
    )

    return ranked_items[:top_n]