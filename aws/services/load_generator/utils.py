import math
from collections import Counter

from schemas import Outcome, Stats


def percentile(values: list[float], share: float) -> float | None:
    """The value that share of the values do not exceed, None if empty."""
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(math.ceil(share * len(ordered)) - 1, 0)]


def summarize(outcomes: list[Outcome]) -> Stats:
    """Counts of every outcome kind, times of the full answers only."""
    answered = [outcome for outcome in outcomes if outcome.ok]
    latencies = [outcome.latency_ms for outcome in answered]
    ttfts = [
        outcome.ttft_ms for outcome in answered if outcome.ttft_ms is not None
    ]
    return Stats(
        requests=len(outcomes),
        errors=len(outcomes) - len(answered),
        kinds=dict(Counter(outcome.kind for outcome in outcomes)),
        latency_p50_ms=percentile(values=latencies, share=0.5),
        latency_p95_ms=percentile(values=latencies, share=0.95),
        latency_max_ms=max(latencies, default=None),
        ttft_p50_ms=percentile(values=ttfts, share=0.5),
        ttft_p95_ms=percentile(values=ttfts, share=0.95),
    )
