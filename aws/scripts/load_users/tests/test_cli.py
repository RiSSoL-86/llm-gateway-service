from botocore.stub import Stubber
from click import Group
from click.testing import CliRunner

from tests.payloads import CREATED, invocation


def test_create_prints_what_the_server_did(
    runner: CliRunner,
    cli: Group,
    server: Stubber,
    sent_commands: list[list[str]],
) -> None:
    server.add_response(
        "get_command_invocation", invocation("Success", stdout=CREATED)
    )

    result = runner.invoke(cli, ["create", "--count=1000", "--yes"])

    assert result.exit_code == 0, result.output
    assert CREATED.strip() in result.output
    assert sent_commands[0][-1].endswith("--count 1000")


def test_nothing_runs_without_a_yes(
    runner: CliRunner, cli: Group, sent_commands: list[list[str]]
) -> None:
    create = runner.invoke(cli, ["create"], input="n\n")
    delete = runner.invoke(cli, ["delete"], input="n\n")

    assert create.exit_code == delete.exit_code == 1
    assert "Aborted" in create.output
    assert "Aborted" in delete.output
    assert sent_commands == []


def test_a_wrong_count_is_not_sent(
    runner: CliRunner, cli: Group, sent_commands: list[list[str]]
) -> None:
    result = runner.invoke(cli, ["create", "--count=0", "--yes"])

    assert result.exit_code == 2
    assert "--count" in result.output
    assert sent_commands == []


def test_a_failed_delete_shows_the_server_output(
    runner: CliRunner, cli: Group, server: Stubber
) -> None:
    server.add_response(
        "get_command_invocation",
        invocation("Failed", stderr="Gateway container is not running\n"),
    )

    result = runner.invoke(cli, ["delete", "--yes"])

    assert result.exit_code == 1
    assert "Gateway container is not running" in result.output
    assert "Failed: server command Failed" in result.output
