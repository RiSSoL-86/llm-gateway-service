from botocore.stub import Stubber
from click import Group
from click.testing import CliRunner

from tests.payloads import LAMBDA_LOG_GROUP, OTHER_RUN_ID, RUN_ID
from tests.stubs import queue_query, queue_report


def test_the_report_is_a_table_with_notes(
    runner: CliRunner, report_cli: Group, report_stubs: dict[str, Stubber]
) -> None:
    queue_report(stubs=report_stubs)

    result = runner.invoke(report_cli, ["report", RUN_ID])

    assert result.exit_code == 0, result.output
    assert (
        f"| {RUN_ID} | 100 | yes | 300 | 6000 | 20.0 | 0.1% (4) "
        "| 341430 / 1198000 | 5131 | 1010 / 1100 | 5050 / 5200 | 3 / 9 / 42 "
        "| 73% | 18.7 / 10.0 | 12% |"
    ) in result.output
    assert f"- {RUN_ID}: client errors: DrainTimeout 4" in result.output
    assert (
        f"- {RUN_ID}: gateway, not 200 ok: 503 upstream_unavailable 4"
        in result.output
    )


def test_a_run_without_logs_is_skipped(
    runner: CliRunner, report_cli: Group, report_stubs: dict[str, Stubber]
) -> None:
    queue_query(logs=report_stubs["logs"], log_group=LAMBDA_LOG_GROUP, rows=[])
    queue_report(stubs=report_stubs)

    result = runner.invoke(report_cli, ["report", OTHER_RUN_ID, RUN_ID])

    assert result.exit_code == 0, result.output
    assert f"Skipped: run {OTHER_RUN_ID}" in result.output
    assert f"| {RUN_ID} |" in result.output


def test_nothing_to_report_fails(
    runner: CliRunner, report_cli: Group, report_stubs: dict[str, Stubber]
) -> None:
    queue_query(logs=report_stubs["logs"], log_group=LAMBDA_LOG_GROUP, rows=[])

    result = runner.invoke(report_cli, ["report", RUN_ID])

    assert result.exit_code == 1
    assert "| Run |" not in result.output


def test_a_refused_read_stops_the_report(
    runner: CliRunner, report_cli: Group, report_stubs: dict[str, Stubber]
) -> None:
    report_stubs["logs"].add_client_error(
        "start_query", service_error_code="AccessDeniedException"
    )

    result = runner.invoke(report_cli, ["report", RUN_ID])

    assert result.exit_code == 1
    assert "Report failed" in result.output


def test_a_wrong_run_id_is_refused(
    runner: CliRunner, report_cli: Group
) -> None:
    result = runner.invoke(report_cli, ["report", "latest"])

    assert result.exit_code == 2
    assert "not a run id" in result.output
