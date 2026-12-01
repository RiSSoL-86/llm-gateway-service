import os
from collections.abc import Iterator

import boto3
import pytest
from botocore.stub import Stubber

from tests.payloads import REGION

os.environ["AWS_DEFAULT_REGION"] = REGION
os.environ["AWS_ACCESS_KEY_ID"] = "test-access-key-id"
os.environ["AWS_SECRET_ACCESS_KEY"] = "test-secret-access-key"
os.environ["AWS_SESSION_TOKEN"] = "test-session-token"


@pytest.fixture
def s3_stub(monkeypatch: pytest.MonkeyPatch) -> Iterator[Stubber]:
    """S3, answering the responses a test queues up."""
    boto3_client = boto3.client("s3")
    monkeypatch.setattr(boto3, "client", lambda service: boto3_client)

    with Stubber(boto3_client) as stubber:
        yield stubber
        stubber.assert_no_pending_responses()


@pytest.fixture
def ssm_stub(monkeypatch: pytest.MonkeyPatch) -> Iterator[Stubber]:
    """SSM, answering the responses a test queues up."""
    boto3_client = boto3.client("ssm")
    monkeypatch.setattr(boto3, "client", lambda service: boto3_client)

    with Stubber(boto3_client) as stubber:
        yield stubber
        stubber.assert_no_pending_responses()


@pytest.fixture
def logs_stub(monkeypatch: pytest.MonkeyPatch) -> Iterator[Stubber]:
    """CloudWatch Logs, answering the responses a test queues up."""
    boto3_client = boto3.client("logs")
    monkeypatch.setattr(boto3, "client", lambda service: boto3_client)

    with Stubber(boto3_client) as stubber:
        yield stubber
        stubber.assert_no_pending_responses()


@pytest.fixture
def cloudwatch_stub(monkeypatch: pytest.MonkeyPatch) -> Iterator[Stubber]:
    """CloudWatch, answering the responses a test queues up."""
    boto3_client = boto3.client("cloudwatch")
    monkeypatch.setattr(boto3, "client", lambda service: boto3_client)

    with Stubber(boto3_client) as stubber:
        yield stubber
        stubber.assert_no_pending_responses()


@pytest.fixture
def lambda_stub(monkeypatch: pytest.MonkeyPatch) -> Iterator[Stubber]:
    """Lambda, answering the responses a test queues up."""
    boto3_client = boto3.client("lambda")
    monkeypatch.setattr(boto3, "client", lambda service: boto3_client)

    with Stubber(boto3_client) as stubber:
        yield stubber
        stubber.assert_no_pending_responses()
