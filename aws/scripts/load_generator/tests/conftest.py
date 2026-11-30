import json
import os
from collections.abc import Iterator
from typing import Any

import boto3
import pytest
from botocore.stub import Stubber
from click import Group
from click.testing import CliRunner

from tests.payloads import FUNCTION, REGION

os.environ["AWS_DEFAULT_REGION"] = REGION
os.environ["AWS_ACCESS_KEY_ID"] = "testing"
os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
os.environ["LAMBDA_FUNCTION_NAME"] = FUNCTION

from aws_lambda_powertools import Logger

import cli as cli_module
from lgs_common.clients import LgsLambdaClient
from services import LoadStarterService


@pytest.fixture
def runner() -> CliRunner:
    """Runs the script in-process."""
    return CliRunner()


@pytest.fixture
def lambda_stub(monkeypatch: pytest.MonkeyPatch) -> Iterator[Stubber]:
    """Lambda, answering the responses a test queues up."""
    boto3_client = boto3.client("lambda", region_name=REGION)
    monkeypatch.setattr(boto3, "client", lambda *args, **kwargs: boto3_client)

    with Stubber(boto3_client) as stubber:
        yield stubber
        stubber.assert_no_pending_responses()


@pytest.fixture
def invocations(lambda_stub: Stubber) -> list[dict[str, Any]]:
    """Every payload handed to Lambda, parsed back."""
    sent: list[dict[str, Any]] = []
    lambda_stub.client.meta.events.register(
        "provide-client-params.lambda.Invoke",
        lambda params, **kwargs: sent.append(json.loads(params["Payload"])),
    )

    return sent


@pytest.fixture
def starter(lambda_stub: Stubber) -> LoadStarterService:
    """A starter queueing the Lambda copies on the stubbed Lambda."""
    return LoadStarterService(
        lambda_client=LgsLambdaClient(
            logger=Logger(service="tests", level="WARNING")
        ),
        function_name=FUNCTION,
    )


@pytest.fixture
def cli(monkeypatch: pytest.MonkeyPatch, starter: LoadStarterService) -> Group:
    """The CLI with its module-level starter on the stubbed Lambda."""
    monkeypatch.setattr(cli_module, "starter", starter)

    return cli_module.cli
