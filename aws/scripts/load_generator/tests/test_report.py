from datetime import UTC, datetime

import pytest
from botocore.stub import Stubber

from exceptions import RunNotFoundError
from services import LoadReportService
from tests.payloads import LAMBDA_LOG_GROUP, RUN_ID
from tests.stubs import queue_query, queue_report


def test_a_finished_run_is_reported(
    reporter: LoadReportService, report_stubs: dict[str, Stubber]
) -> None:
    queue_report(stubs=report_stubs)

    report = reporter.execute(run_id=RUN_ID)

    run = report.run
    assert run.started == datetime(2026, 10, 1, 10, 0, tzinfo=UTC)
    assert run.finished == datetime(2026, 10, 1, 10, 5, 30, tzinfo=UTC)
    assert (run.workers_started, run.workers_finished) == (2, 2)
    assert run.clients == 100
    assert (run.requests, run.errors) == (6000, 4)
    assert run.kinds == {"200": 5996, "DrainTimeout": 4}
    assert (report.ttft_p50_ms, report.ttft_p95_ms) == (1010.0, 1100.0)
    assert (report.latency_p50_ms, report.latency_p95_ms) == (5050.0, 5200.0)
    assert report.gateway.requests == 5994
    assert report.gateway.overhead_p95_ms == 8.9
    assert report.gateway.not_ok == {"503 upstream_unavailable": 4}
    assert (report.gateway_cpu_max, report.mock_cpu_max) == (73.4, 12.0)


def test_a_run_without_logs_is_not_found(
    reporter: LoadReportService, report_stubs: dict[str, Stubber]
) -> None:
    queue_query(logs=report_stubs["logs"], log_group=LAMBDA_LOG_GROUP, rows=[])

    with pytest.raises(RunNotFoundError):
        reporter.execute(run_id=RUN_ID)
