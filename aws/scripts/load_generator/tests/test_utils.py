from datetime import UTC, datetime

from schemas import GatewayStats, RunLog, RunReport
from tests.payloads import RUN_ID
from utils import render_table


def make_report() -> RunReport:
    """A plain run still running: one copy of two finished, no stream."""
    return RunReport(
        run=RunLog(
            run_id=RUN_ID,
            started=datetime(2026, 10, 1, 10, 0, tzinfo=UTC),
            finished=None,
            workers_started=2,
            workers_finished=1,
            clients=20,
            duration_seconds=60,
            stream=False,
            requests=0,
            errors=0,
            kinds={},
        ),
        ttft_p50_ms=None,
        ttft_p95_ms=None,
        latency_p50_ms=None,
        latency_p95_ms=None,
        gateway=GatewayStats(
            requests=0,
            not_ok={},
            prompt_tokens=0,
            completion_tokens=0,
            overhead_p50_ms=None,
            overhead_p95_ms=None,
            overhead_max_ms=None,
        ),
        gateway_cpu_max=None,
        gateway_network_in_bytes=None,
        gateway_network_out_bytes=None,
        mock_cpu_max=None,
    )


def test_missing_numbers_are_dashes_and_partial_runs_noted() -> None:
    table = render_table(reports=[make_report()])

    lines = table.splitlines()
    assert lines[0].startswith("| Run | Clients |")
    assert lines[2] == (
        f"| {RUN_ID} | 20 | no | 60 | 0 | 0.0 | 0.0% (0) | 0 / 0 | 0 "
        "| - / - | - / - | - / - / - | - | - / - | - |"
    )
    assert lines[-1] == (
        f"- {RUN_ID}: 1 of 2 workers finished, the numbers are partial"
    )
