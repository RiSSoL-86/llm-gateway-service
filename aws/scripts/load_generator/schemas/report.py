from datetime import datetime

from pydantic import BaseModel


class WorkerTotals(BaseModel):
    """Totals one copy logged when it finished."""

    requests: int
    errors: int
    kinds: dict[str, int]


class RunLog(BaseModel):
    """What the load generator copies logged about one run."""

    run_id: str
    started: datetime
    # The last copy's end, None while none has finished
    finished: datetime | None
    workers_started: int
    workers_finished: int
    clients: int
    duration_seconds: int
    stream: bool
    requests: int
    errors: int
    kinds: dict[str, int]


class GatewayStats(BaseModel):
    """Load test requests of the run as the gateway logged them."""

    requests: int
    # Requests that did not end 200 ok, by `status outcome`
    not_ok: dict[str, int]
    prompt_tokens: int
    completion_tokens: int
    overhead_p50_ms: float | None
    overhead_p95_ms: float | None
    overhead_max_ms: float | None


class RunReport(BaseModel):
    """One row of the report: load, tokens, answer times, errors, servers."""

    run: RunLog
    ttft_p50_ms: float | None
    ttft_p95_ms: float | None
    latency_p50_ms: float | None
    latency_p95_ms: float | None
    gateway: GatewayStats
    gateway_cpu_max: float | None
    # Bytes the gateway machines got and sent over the metric periods
    gateway_network_in_bytes: float | None
    gateway_network_out_bytes: float | None
    mock_cpu_max: float | None
