import pytest
from botocore.stub import Stubber

from enums import LoadUsersAction
from exceptions import LoadUsersFailedError
from schemas import LoadUsersCommand
from services import LoadUsersService
from tests.conftest import make_service
from tests.payloads import (
    BUCKET,
    CREATED,
    INSTANCE_PARAMETER,
    invocation,
)

CREATE = LoadUsersCommand(action=LoadUsersAction.CREATE, count=1000)
DELETE = LoadUsersCommand(action=LoadUsersAction.DELETE)


def test_create_runs_manage_py_in_the_gateway_container(
    service: LoadUsersService,
    server: Stubber,
    sent_commands: list[list[str]],
) -> None:
    server.add_client_error(
        "get_command_invocation", service_error_code="InvocationDoesNotExist"
    )
    server.add_response("get_command_invocation", invocation("InProgress"))
    server.add_response(
        "get_command_invocation", invocation("Success", stdout=CREATED)
    )

    assert service.execute(command=CREATE) == CREATED
    assert sent_commands == [
        [
            "set -e",
            "container=$(docker ps -q --filter "
            "label=com.docker.compose.service=llm-gateway-service "
            "| head -n 1)",
            'test -n "$container" || '
            '{ echo "Gateway container is not running" >&2; exit 1; }',
            'docker exec "$container" python manage.py create_load_users '
            f"--bucket {BUCKET} --key keys.txt --count 1000",
        ]
    ]


def test_delete_sends_no_count(
    service: LoadUsersService,
    server: Stubber,
    sent_commands: list[list[str]],
) -> None:
    server.add_response("get_command_invocation", invocation("Success"))

    service.execute(command=DELETE)

    assert sent_commands[0][-1] == (
        'docker exec "$container" python manage.py delete_load_users '
        f"--bucket {BUCKET} --key keys.txt"
    )


def test_a_failed_command_raises_with_its_output(
    service: LoadUsersService, server: Stubber
) -> None:
    server.add_response(
        "get_command_invocation",
        invocation("Failed", stderr="Gateway container is not running\n"),
    )

    with pytest.raises(LoadUsersFailedError) as raised:
        service.execute(command=CREATE)

    assert str(raised.value) == "server command Failed"
    assert raised.value.output == "Gateway container is not running\n"


def test_a_missing_server_raises_before_sending(
    service: LoadUsersService, ssm_stub: Stubber
) -> None:
    ssm_stub.add_client_error(
        "get_parameter",
        service_error_code="ParameterNotFound",
        expected_params={"Name": INSTANCE_PARAMETER},
    )

    with pytest.raises(LoadUsersFailedError, match="ParameterNotFound"):
        service.execute(command=CREATE)


def test_the_wait_ends_when_the_server_keeps_silent(
    server: Stubber,
) -> None:
    server.add_response("get_command_invocation", invocation("Pending"))

    with pytest.raises(LoadUsersFailedError, match="no answer"):
        make_service(wait_seconds=0).execute(command=CREATE)


def test_the_count_is_kept_within_the_limits() -> None:
    with pytest.raises(ValueError):
        LoadUsersCommand(action=LoadUsersAction.CREATE, count=10001)
