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
from lgs_common.clients import (
    LgsCloudWatchClient,
    LgsLambdaClient,
    LgsLogsClient,
    LgsSsmClient,
)
from services import LoadReportService, LoadStarterService
from tests.payloads import (
    GATEWAY_LOG_GROUP,
    LAMBDA_LOG_GROUP,
    MOCK_PATH,
    NAMESPACE,
    SERVERS_PATH,
)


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


@pytest.fixture
def report_stubs(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[dict[str, Stubber]]:
    """Logs, CloudWatch and SSM, each answering what a test queues up."""
    clients: dict[str, Any] = {
        "logs": boto3.client("logs", region_name=REGION),
        "cloudwatch": boto3.client("cloudwatch", region_name=REGION),
        "ssm": boto3.client("ssm", region_name=REGION),
    }
    monkeypatch.setattr(
        boto3, "client", lambda service, *args, **kwargs: clients[service]
    )
    stubbers = {
        service: Stubber(client) for service, client in clients.items()
    }
    for stubber in stubbers.values():
        stubber.activate()

    yield stubbers

    for stubber in stubbers.values():
        stubber.assert_no_pending_responses()
        stubber.deactivate()


@pytest.fixture
def reporter(report_stubs: dict[str, Stubber]) -> LoadReportService:
    """A reporter reading the stubbed Logs, CloudWatch and SSM."""
    logger = Logger(service="tests", level="WARNING")
    return LoadReportService(
        logs_client=LgsLogsClient(logger=logger, poll_seconds=0),
        cloudwatch_client=LgsCloudWatchClient(logger=logger),
        ssm_client=LgsSsmClient(logger=logger),
        lambda_log_group=LAMBDA_LOG_GROUP,
        gateway_log_group=GATEWAY_LOG_GROUP,
        metrics_namespace=NAMESPACE,
        servers_path=SERVERS_PATH,
        mock_path=MOCK_PATH,
    )


@pytest.fixture
def report_cli(
    monkeypatch: pytest.MonkeyPatch, reporter: LoadReportService
) -> Group:
    """The CLI with its module-level reporter on the stubbed AWS."""
    monkeypatch.setattr(cli_module, "reporter", reporter)

    return cli_module.cli
