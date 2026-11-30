from schemas import Outcome
from utils import percentile, summarize


def test_percentile_takes_the_nearest_rank() -> None:
    values = [float(value) for value in range(1, 101)]

    assert percentile(values=values, share=0.5) == 50
    assert percentile(values=values, share=0.95) == 95
    assert percentile(values=[7.0], share=0.95) == 7
    assert percentile(values=[], share=0.5) is None


def test_summary_times_only_the_full_answers() -> None:
    outcomes = [
        Outcome(status=200, latency_ms=100, ttft_ms=10),
        Outcome(status=200, latency_ms=300, ttft_ms=30),
        Outcome(status=429, latency_ms=5),
        Outcome(status=None, latency_ms=60_000, error="ReadTimeout"),
        Outcome(status=200, latency_ms=900, error="StreamIncomplete"),
    ]

    stats = summarize(outcomes=outcomes)

    assert stats.requests == 5
    assert stats.errors == 3
    assert stats.kinds == {
        "200": 2,
        "429": 1,
        "ReadTimeout": 1,
        "StreamIncomplete": 1,
    }
    assert stats.latency_p50_ms == 100
    assert stats.latency_max_ms == 300
    assert stats.ttft_p95_ms == 30


def test_summary_of_nothing_has_no_times() -> None:
    stats = summarize(outcomes=[])

    assert stats.requests == 0
    assert stats.latency_p50_ms is None
    assert stats.ttft_p50_ms is None
