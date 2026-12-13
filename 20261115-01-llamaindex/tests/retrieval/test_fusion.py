
import pytest

from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.schemas import RetrievalResult


def make_result(id: str) -> RetrievalResult:
    return RetrievalResult(
        id=id,
        score=0.9,
        text=f"text-{id}",
        metadata={"source": "test.txt"},
    )


def test_rrf_merge_and_deduplicate():
    dense = [
        make_result("A"),
        make_result("B"),
        make_result("C"),
    ]

    bm25 = [
        make_result("B"),
        make_result("A"),
        make_result("D"),
    ]

    results = reciprocal_rank_fusion(
        [dense, bm25],
        top_k=4,
        k=60,
    )

    assert len(results) == 4

    # A 和 B 都出现在两路结果中
    assert results[0].id in {"A", "B"}
    assert results[1].id in {"A", "B"}

    assert results[2].id in {"C", "D"}
    assert results[3].id in {"C", "D"}

    assert results[0].score > results[2].score


def test_rrf_top_k():
    results = reciprocal_rank_fusion(
        [[make_result("A"), make_result("B")]],
        top_k=1,
    )

    assert len(results) == 1
    assert results[0].id == "A"


@pytest.mark.parametrize(
    "top_k,k",
    [(0, 60), (-1, 60), (5, 0), (5, -1)],
)
def test_rrf_invalid_arguments(top_k, k):
    with pytest.raises(ValueError):
        reciprocal_rank_fusion(
            [[make_result("A")]],
            top_k=top_k,
            k=k,
        )

def test_rrf_empty_results():
    assert reciprocal_rank_fusion([]) == []
    assert reciprocal_rank_fusion([[], []]) == []

def test_rrf_score_calculation():
    dense = [
        make_result("A"),
        make_result("B"),
    ]

    bm25 = [
        make_result("B"),
        make_result("A"),
    ]

    results = reciprocal_rank_fusion(
        [dense, bm25],
        top_k=2,
        k=60,
    )

    scores = {result.id: result.score for result in results}

    expected_a = 1 / 61 + 1 / 62
    expected_b = 1 / 62 + 1 / 61

    assert scores["A"] == pytest.approx(expected_a)
    assert scores["B"] == pytest.approx(expected_b)

def test_rrf_does_not_modify_original_results():
    original = make_result("A")
    original_score = original.score

    reciprocal_rank_fusion([[original]])

    assert original.score == original_score

def test_rrf_custom_weights():
    dense = [
        make_result("A"),
        make_result("B"),
    ]

    bm25 = [
        make_result("B"),
        make_result("A"),
    ]

    results = reciprocal_rank_fusion(
        [dense, bm25],
        weights=[2.0, 1.0],
        k=60,
    )

    scores = {result.id: result.score for result in results}

    expected_a = 2 / 61 + 1 / 62
    expected_b = 2 / 62 + 1 / 61

    assert scores["A"] == pytest.approx(expected_a)
    assert scores["B"] == pytest.approx(expected_b)
    assert scores["A"] > scores["B"]


def test_rrf_weights_count_mismatch():
    with pytest.raises(ValueError, match="weights 数量"):
        reciprocal_rank_fusion(
            [[make_result("A")], [make_result("B")]],
            weights=[1.0],
        )


@pytest.mark.parametrize(
    "weights",
    [
        [0.0],
        [-1.0],
        [0.0, 1.0],
        [-1.0, 1.0],
    ],
)
def test_rrf_invalid_weights(weights):
    result_lists = [
        [make_result("A")]
        for _ in weights
    ]

    with pytest.raises(ValueError, match="weights"):
        reciprocal_rank_fusion(
            result_lists,
            weights=weights,
        )


def test_rrf_default_weights():
    result_lists = [
        [make_result("A")],
        [make_result("A")],
    ]

    default_results = reciprocal_rank_fusion(result_lists)

    explicit_results = reciprocal_rank_fusion(
        result_lists,
        weights=[1.0, 1.0],
    )

    assert default_results[0].score == pytest.approx(
        explicit_results[0].score
    )

# uv run pytest tests/retrieval/test_fusion.py -v