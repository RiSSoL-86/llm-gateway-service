from pydantic import BaseModel


class Stats(BaseModel):
    """Requests of a window or a whole run: counts and answer times."""

    requests: int
    errors: int
    kinds: dict[str, int]
    latency_p50_ms: float | None
    latency_p95_ms: float | None
    latency_max_ms: float | None
    ttft_p50_ms: float | None
    ttft_p95_ms: float | None
