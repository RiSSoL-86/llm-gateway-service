import json
from typing import Any

REGION = "test-region-1"
FUNCTION = "test-load-generator"
QUEUED = {"StatusCode": 202}

RUN_ID = "20261001T100000-a1b2c3"
OTHER_RUN_ID = "20261001T100000-ffffff"
LAMBDA_LOG_GROUP = "/test/lambdas/load-generator"
GATEWAY_LOG_GROUP = "/test/servers"
NAMESPACE = "Test/LoadGenerator"
SERVERS_PATH = "/test/servers"
MOCK_PATH = "/test/mock-open-router"
GATEWAY_INSTANCE = "i-0123456789abcdef0"
MOCK_INSTANCE = "i-0fedcba9876543210"


def event_line(run_id: str, worker_index: int) -> str:
    """The event a copy logs first."""
    return json.dumps(
        {
            "level": "INFO",
            "message": {
                "concurrency": 50,
                "duration_seconds": 300,
                "stream": True,
                "model": "openai/gpt-4o-mini",
                "max_tokens": 200,
                "pause_seconds": 0,
                "run_id": run_id,
                "worker_index": worker_index,
            },
        }
    )


def finished_line(run_id: str, worker_index: int) -> str:
    """The totals a copy logs last."""
    return json.dumps(
        {
            "level": "INFO",
            "message": "Worker finished",
            "run_id": run_id,
            "worker_index": worker_index,
            "data": {
                "requests": 3000,
                "errors": 2,
                "kinds": {"200": 2998, "DrainTimeout": 2},
                "latency_p50_ms": 5050.0,
                "latency_p95_ms": 5200.0,
                "latency_max_ms": 7000.0,
                "ttft_p50_ms": 1010.0,
                "ttft_p95_ms": 1100.0,
            },
        }
    )


RUN_ROWS = [
    {
        "@timestamp": "2026-10-01 10:00:03.000",
        "@message": event_line(RUN_ID, 0),
    },
    {
        "@timestamp": "2026-10-01 10:00:03.100",
        "@message": event_line(RUN_ID, 1),
    },
    {"@timestamp": "2026-10-01 10:00:04.000", "@message": "START RequestId"},
    {
        "@timestamp": "2026-10-01 10:00:05.000",
        "@message": event_line(OTHER_RUN_ID, 0),
    },
    {
        "@timestamp": "2026-10-01 10:05:20.000",
        "@message": finished_line(RUN_ID, 0),
    },
    {
        "@timestamp": "2026-10-01 10:05:30.000",
        "@message": finished_line(RUN_ID, 1),
    },
]

GATEWAY_ROWS = [
    {
        "status": "200",
        "outcome": "ok",
        "requests": "5990",
        "tokens_in": "341430",
        "tokens_out": "1198000",
        "overhead_p50": "3.2",
        "overhead_p95": "8.9",
        "overhead_max": "41.5",
    },
    {
        "status": "503",
        "outcome": "upstream_unavailable",
        "requests": "4",
        "overhead_p50": "1.0",
        "overhead_p95": "1.0",
        "overhead_max": "1.0",
    },
]

METRIC_VALUES = {
    "ttft_p50": [1010.0],
    "ttft_p95": [1100.0],
    "latency_p50": [5050.0],
    "latency_p95": [5200.0],
    "gateway_cpu_0": [73.4],
    "gateway_network_in_0": [700_000_000.0],
    "gateway_network_out_0": [375_000_000.0],
    "mock_cpu": [12.0],
}


def insights_results(rows: list[dict[str, str]]) -> dict[str, Any]:
    """Logs Insights answer of a finished query with the rows."""
    return {
        "status": "Complete",
        "results": [
            [{"field": field, "value": value} for field, value in row.items()]
            for row in rows
        ],
    }
