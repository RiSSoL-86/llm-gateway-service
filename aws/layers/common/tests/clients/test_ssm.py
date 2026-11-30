import pytest
from aws_lambda_powertools import Logger
from botocore.exceptions import ClientError
from botocore.stub import Stubber

from lgs_common.clients import LgsSsmClient
from lgs_common.schemas import ShellInvocation
from tests.payloads import COMMAND_ID, INSTANCE_ID, PARAMETER, SERVERS_PATH

COMMANDS = ["set -e", "echo done"]


def make_client() -> LgsSsmClient:
    """A client on the stubbed SSM."""
    return LgsSsmClient(logger=Logger(service="tests"))


def test_a_parameter_is_read(ssm_stub: Stubber) -> None:
    ssm_stub.add_response(
        method="get_parameter",
        service_response={"Parameter": {"Value": INSTANCE_ID}},
        expected_params={"Name": PARAMETER},
    )

    assert make_client().get_parameter(name=PARAMETER) == INSTANCE_ID


def test_a_missing_parameter_is_logged_and_raises(
    ssm_stub: Stubber, caplog: pytest.LogCaptureFixture
) -> None:
    ssm_stub.add_client_error(
        method="get_parameter", service_error_code="ParameterNotFound"
    )

    with pytest.raises(ClientError):
        make_client().get_parameter(name=PARAMETER)

    assert "SSM parameter read failed" in caplog.messages


def test_the_parameters_under_a_path_are_read(ssm_stub: Stubber) -> None:
    ssm_stub.add_response(
        method="get_parameters_by_path",
        service_response={
            "Parameters": [
                {"Name": PARAMETER, "Value": INSTANCE_ID},
                {"Name": f"{SERVERS_PATH}/1/host", "Value": "gw.test"},
            ]
        },
        expected_params={"Path": SERVERS_PATH, "Recursive": True},
    )

    parameters = make_client().get_parameters_by_path(path=SERVERS_PATH)

    assert parameters == {
        PARAMETER: INSTANCE_ID,
        f"{SERVERS_PATH}/1/host": "gw.test",
    }


def test_a_failed_path_read_is_logged_and_raises(
    ssm_stub: Stubber, caplog: pytest.LogCaptureFixture
) -> None:
    ssm_stub.add_client_error(
        method="get_parameters_by_path", service_error_code="AccessDenied"
    )

    with pytest.raises(ClientError):
        make_client().get_parameters_by_path(path=SERVERS_PATH)

    assert "SSM parameters read failed" in caplog.messages


def test_the_shell_commands_are_sent_with_the_timeout(
    ssm_stub: Stubber,
) -> None:
    ssm_stub.add_response(
        method="send_command",
        service_response={"Command": {"CommandId": COMMAND_ID}},
        expected_params={
            "InstanceIds": [INSTANCE_ID],
            "DocumentName": "AWS-RunShellScript",
            "Parameters": {
                "commands": COMMANDS,
                "executionTimeout": ["600"],
            },
        },
    )

    command_id = make_client().send_shell(
        instance_id=INSTANCE_ID, commands=COMMANDS, timeout_seconds=600
    )

    assert command_id == COMMAND_ID


def test_a_refused_command_is_logged_and_raises(
    ssm_stub: Stubber, caplog: pytest.LogCaptureFixture
) -> None:
    ssm_stub.add_client_error(
        method="send_command", service_error_code="InvalidInstanceId"
    )

    with pytest.raises(ClientError):
        make_client().send_shell(
            instance_id=INSTANCE_ID, commands=COMMANDS, timeout_seconds=600
        )

    assert "SSM command failed to start" in caplog.messages


def test_the_invocation_state_and_output_are_read(ssm_stub: Stubber) -> None:
    ssm_stub.add_response(
        method="get_command_invocation",
        service_response={
            "Status": "Success",
            "StandardOutputContent": "done\n",
            "StandardErrorContent": "",
        },
        expected_params={"CommandId": COMMAND_ID, "InstanceId": INSTANCE_ID},
    )

    invocation = make_client().get_invocation(
        command_id=COMMAND_ID, instance_id=INSTANCE_ID
    )

    assert invocation == ShellInvocation(
        status="Success", stdout="done\n", stderr=""
    )


def test_an_invocation_not_yet_known_is_none(ssm_stub: Stubber) -> None:
    ssm_stub.add_client_error(
        method="get_command_invocation",
        service_error_code="InvocationDoesNotExist",
    )

    invocation = make_client().get_invocation(
        command_id=COMMAND_ID, instance_id=INSTANCE_ID
    )

    assert invocation is None


def test_a_failed_state_read_is_logged_and_raises(
    ssm_stub: Stubber, caplog: pytest.LogCaptureFixture
) -> None:
    ssm_stub.add_client_error(
        method="get_command_invocation", service_error_code="AccessDenied"
    )

    with pytest.raises(ClientError):
        make_client().get_invocation(
            command_id=COMMAND_ID, instance_id=INSTANCE_ID
        )

    assert "SSM command state read failed" in caplog.messages
