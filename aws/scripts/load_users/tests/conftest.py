import os
from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from botocore.stub import ANY, Stubber
from click import Group
from click.testing import CliRunner

from tests.payloads import (
    BUCKET,
    BUCKET_PARAMETER,
    COMMAND_ID,
    INSTANCE_ID,
    INSTANCE_PARAMETER,
    KEYS_OBJECT,
    REGION,
    parameter,
)

os.environ["AWS_DEFAULT_REGION"] = REGION
os.environ["AWS_ACCESS_KEY_ID"] = "testing"
os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"

from aws_lambda_powertools import Logger

import cli as cli_module
from lgs_common.clients import LgsSsmClient
from services import LoadUsersService


@pytest.fixture
def runner() -> CliRunner:
    """Runs the script in-process."""
    return CliRunner()


@pytest.fixture
def ssm_stub(monkeypatch: pytest.MonkeyPatch) -> Iterator[Stubber]:
    """SSM, answering the responses a test queues up."""
    boto3_client = boto3.client("ssm", region_name=REGION)
    monkeypatch.setattr(boto3, "client", lambda *args, **kwargs: boto3_client)

    with Stubber(boto3_client) as stubber:
        yield stubber
        stubber.assert_no_pending_responses()


@pytest.fixture
def sent_commands(ssm_stub: Stubber) -> list[list[str]]:
    """Every shell command list sent to the server."""
    sent: list[list[str]] = []
    ssm_stub.client.meta.events.register(
        "provide-client-params.ssm.SendCommand",
        lambda params, **kwargs: sent.append(params["Parameters"]["commands"]),
    )

    return sent


@pytest.fixture
def server(ssm_stub: Stubber) -> Stubber:
    """SSM that knows the server and the bucket and takes the command."""
    ssm_stub.add_response(
        "get_parameter",
        parameter(value=INSTANCE_ID),
        {"Name": INSTANCE_PARAMETER},
    )
    ssm_stub.add_response(
        "get_parameter", parameter(value=BUCKET), {"Name": BUCKET_PARAMETER}
    )
    ssm_stub.add_response(
        "send_command",
        {"Command": {"CommandId": COMMAND_ID}},
        {
            "InstanceIds": [INSTANCE_ID],
            "DocumentName": "AWS-RunShellScript",
            "Parameters": {
                "commands": ANY,
                "executionTimeout": ["600"],
            },
        },
    )

    return ssm_stub


def make_service(**kwargs: Any) -> LoadUsersService:
    """A service on the stubbed SSM that polls without sleeping."""
    return LoadUsersService(
        ssm_client=LgsSsmClient(
            logger=Logger(service="tests", level="WARNING")
        ),
        instance_parameter=INSTANCE_PARAMETER,
        bucket_parameter=BUCKET_PARAMETER,
        keys_object=KEYS_OBJECT,
        poll_seconds=0,
        **kwargs,
    )


@pytest.fixture
def service(ssm_stub: Stubber) -> LoadUsersService:
    """The service polling the stubbed SSM."""
    return make_service()


@pytest.fixture
def cli(monkeypatch: pytest.MonkeyPatch, service: LoadUsersService) -> Group:
    """The CLI with its module-level service on the stubbed SSM."""
    monkeypatch.setattr(cli_module, "service", service)

    return cli_module.cli
