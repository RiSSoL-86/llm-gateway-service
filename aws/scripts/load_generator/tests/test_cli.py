from typing import Any

from botocore.stub import Stubber
from click import Group
from click.testing import CliRunner

from tests.payloads import QUEUED


def test_the_load_goes_to_the_lambda(
    runner: CliRunner,
    cli: Group,
    lambda_stub: Stubber,
    invocations: list[dict[str, Any]],
) -> None:
    lambda_stub.add_response("invoke", QUEUED)
    lambda_stub.add_response("invoke", QUEUED)

    result = runner.invoke(
        cli,
        [
            "start",
            "--workers=2",
            "--concurrency=20",
            "--duration=60",
            "--stream=true",
            "--yes",
        ],
    )

    assert result.exit_code == 0, result.output
    assert len(invocations) == 2
    assert invocations[0]["duration_seconds"] == 60
    assert invocations[0]["ramp_seconds"] == 30
    run_id = invocations[0]["run_id"]
    assert f"Started run {run_id}: 2 workers, 40 clients" in result.output
    assert f"Run = {run_id}" in result.output


def test_the_load_starts_only_after_a_yes(
    runner: CliRunner, cli: Group, lambda_stub: Stubber
) -> None:
    lambda_stub.add_response("invoke", QUEUED)

    refused = runner.invoke(cli, ["start"], input="n\n")
    agreed = runner.invoke(cli, ["start"], input="y\n")

    assert refused.exit_code == 1
    assert "Aborted" in refused.output
    assert agreed.exit_code == 0, agreed.output


def test_a_wrong_load_is_not_sent(
    runner: CliRunner, cli: Group, invocations: list[dict[str, Any]]
) -> None:
    result = runner.invoke(cli, ["start", "--workers=101", "--yes"])

    assert result.exit_code == 2
    assert "workers" in result.output
    assert invocations == []


def test_a_refused_start_stops_the_script(
    runner: CliRunner, cli: Group, lambda_stub: Stubber
) -> None:
    lambda_stub.add_client_error(
        "invoke", service_error_code="AccessDeniedException"
    )

    result = runner.invoke(cli, ["start", "--yes"])

    assert result.exit_code == 1
    assert "Start failed" in result.output
    assert "Already running" not in result.output


def test_a_start_failed_halfway_names_the_running_run(
    runner: CliRunner,
    cli: Group,
    lambda_stub: Stubber,
    invocations: list[dict[str, Any]],
) -> None:
    lambda_stub.add_response("invoke", QUEUED)
    lambda_stub.add_client_error(
        "invoke", service_error_code="TooManyRequestsException"
    )

    result = runner.invoke(cli, ["start", "--workers=2", "--yes"])

    assert result.exit_code == 1
    run_id = invocations[0]["run_id"]
    assert f"Already running: 1 workers of run {run_id}" in result.output


def test_a_ramp_longer_than_the_load_is_not_sent(
    runner: CliRunner, cli: Group, invocations: list[dict[str, Any]]
) -> None:
    result = runner.invoke(
        cli, ["start", "--duration=60", "--ramp=60", "--yes"]
    )

    assert result.exit_code == 2
    assert "ramp_seconds" in result.output
    assert invocations == []


def test_a_short_load_joins_over_its_first_half(
    runner: CliRunner,
    cli: Group,
    lambda_stub: Stubber,
    invocations: list[dict[str, Any]],
) -> None:
    lambda_stub.add_response("invoke", QUEUED)

    result = runner.invoke(cli, ["start", "--duration=20", "--yes"])

    assert result.exit_code == 0, result.output
    assert invocations[0]["ramp_seconds"] == 10
