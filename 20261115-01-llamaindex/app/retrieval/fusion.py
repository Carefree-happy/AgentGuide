
from app.monitoring.decorators import monitor_time
from app.retrieval.schemas import RetrievalResult

@monitor_time(
    metric_path="retrieval.rrf_fusion_ms",
    count_path="retrieval.rrf_call_count",
)
def reciprocal_rank_fusion(
    result_lists: list[list[RetrievalResult]],
    top_k: int = 20,
    k: int = 60,
    weights: list[float] | None = None,
) -> list[RetrievalResult]:
    """
    Reciprocal Rank Fusion

    RRF(d) = sum(w_i / (k + rank_i(d)))

    rank 从 1 开始。
    """

    if top_k <= 0:
        raise ValueError("top_k 必须大于 0")

    if k <= 0:
        raise ValueError("k 必须大于 0")

    if weights is None:
        weights = [1.0] * len(result_lists)

    if len(weights) != len(result_lists):
        raise ValueError("weights 数量必须与 result_lists 数量一致")

    if any(weight <= 0 for weight in weights):
        raise ValueError("weights 必须全部大于 0")

    scores: dict[str, float] = {}
    results: dict[str, RetrievalResult] = {}

    for result_list, weight in zip(result_lists, weights):
        for rank, result in enumerate(result_list, start=1):
            result_id = result.id

            scores[result_id] = (
                scores.get(result_id, 0.0)
                + weight / (k + rank)
            )

            if result_id not in results:
                results[result_id] = result

    sorted_ids = sorted(
        scores,
        key=lambda result_id: scores[result_id],
        reverse=True,
    )

    fused_results = []

    for result_id in sorted_ids[:top_k]:
        original = results[result_id]

        fused_results.append(
            RetrievalResult(
                id=original.id,
                score=scores[result_id],
                text=original.text,
                metadata=original.metadata,
            )
        )

    return fused_results

