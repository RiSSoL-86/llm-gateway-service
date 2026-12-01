from datetime import UTC, datetime

import pytest
from botocore.stub import ANY, Stubber

from exceptions import RunNotFoundError
from services import LoadReportService
from tests.payloads import LAMBDA_LOG_GROUP, RUN_ID, insights_results
from tests.stubs import queue_query, queue_report


def test_a_finished_run_is_reported(
    reporter: LoadReportService, report_stubs: dict[str, Stubber]
) -> None:
    queue_report(stubs=report_stubs)

    report = reporter.execute(run_id=RUN_ID)

    run = report.run
    # AWS's time of the first copy, not the time in the run id
    assert run.started == datetime(2026, 10, 1, 10, 0, 3, tzinfo=UTC)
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
    gateway = report.gateway
    assert (gateway.prompt_tokens, gateway.completion_tokens) == (
        341430,
        1198000,
    )
    assert (report.gateway_cpu_max, report.mock_cpu_max) == (73.4, 12.0)
    assert report.gateway_network_in_bytes == 700_000_000.0
    assert report.gateway_network_out_bytes == 375_000_000.0


def test_a_run_without_logs_is_not_found(
    reporter: LoadReportService, report_stubs: dict[str, Stubber]
) -> None:
    queue_query(logs=report_stubs["logs"], log_group=LAMBDA_LOG_GROUP, rows=[])

    with pytest.raises(RunNotFoundError):
        reporter.execute(run_id=RUN_ID)


def test_copies_are_looked_for_around_the_run_id_time(
    reporter: LoadReportService, report_stubs: dict[str, Stubber]
) -> None:
    # The computer that started the run may have its clock off
    report_stubs["logs"].add_response(
        method="start_query",
        service_response={"queryId": "q"},
        expected_params={
            "logGroupName": LAMBDA_LOG_GROUP,
            "startTime": int(
                datetime(2026, 10, 1, 9, 45, tzinfo=UTC).timestamp()
            ),
            "endTime": int(
                datetime(2026, 10, 1, 10, 35, tzinfo=UTC).timestamp()
            ),
            "queryString": ANY,
            "limit": ANY,
        },
    )
    report_stubs["logs"].add_response(
        method="get_query_results",
        service_response=insights_results(rows=[]),
        expected_params={"queryId": "q"},
    )

    with pytest.raises(RunNotFoundError):
        reporter.execute(run_id=RUN_ID)
