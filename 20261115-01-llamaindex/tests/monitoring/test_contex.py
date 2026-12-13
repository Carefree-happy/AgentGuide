
from concurrent.futures import ThreadPoolExecutor

from app.monitoring.context import (
    get_metrics,
    reset_metrics,
    set_metrics,
)
from app.monitoring.metrics import RagMetrics


def test_get_metrics_without_context():
    assert get_metrics() is None


def test_set_and_get_metrics():
    metrics = RagMetrics()

    token = set_metrics(metrics)

    try:
        assert get_metrics() is metrics
    finally:
        reset_metrics(token)


def test_reset_metrics():
    metrics = RagMetrics()

    token = set_metrics(metrics)
    reset_metrics(token)

    assert get_metrics() is None


def test_metrics_context_is_isolated_between_threads():
    def worker():
        metrics = RagMetrics()
        token = set_metrics(metrics)

        try:
            return get_metrics()
        finally:
            reset_metrics(token)

    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(worker)
        second = executor.submit(worker)

    assert first.result() is not second.result()

# uv run pytest tests/monitoring/ -v