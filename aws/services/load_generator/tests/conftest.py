import os
from collections.abc import Callable
from typing import Any, cast

import httpx
import pytest

from tests.payloads import (
    GATEWAY_URL,
    KEYS_BUCKET,
    KEYS_OBJECT,
    SECRET_KEYS,
    FakeReporter,
    FakeS3,
    FakeShooter,
    Gateway,
)

os.environ["POWERTOOLS_SERVICE_NAME"] = "load-generator"

os.environ["AWS_DEFAULT_REGION"] = "test-region-1"
os.environ["GATEWAY_URL"] = GATEWAY_URL
os.environ["KEYS_BUCKET"] = KEYS_BUCKET
os.environ["KEYS_OBJECT"] = KEYS_OBJECT
os.environ["METRICS_NAMESPACE"] = "Tests"

from aws_lambda_powertools import Logger

import handler as lambda_module
from lgs_common.clients import LgsS3Client
from services import (
    KeysPickerService,
    LoadShooterService,
    MetricsReporterService,
)

type MakeShooter = Callable[[Gateway], LoadShooterService]


@pytest.fixture
def s3_client() -> FakeS3:
    """S3 holding the test keys, one per line."""
    return FakeS3(content="\n".join(SECRET_KEYS).encode())


@pytest.fixture
def keys_picker(s3_client: FakeS3) -> KeysPickerService:
    """A picker reading the keys from the fake S3."""
    return KeysPickerService(
        logger=Logger(service="tests"),
        s3_client=cast("LgsS3Client", s3_client),
        bucket=KEYS_BUCKET,
        key=KEYS_OBJECT,
    )


@pytest.fixture
def reporter() -> FakeReporter:
    """Reporter keeping the windows."""
    return FakeReporter()


@pytest.fixture
def gateway() -> Gateway:
    """Gateway answering 200 with a full answer."""
    return Gateway()


@pytest.fixture
def make_shooter(reporter: FakeReporter) -> MakeShooter:
    """A shooter sending to the given fake gateway, windows of 0.05 s."""

    def make(gateway: Gateway) -> LoadShooterService:
        return LoadShooterService(
            logger=Logger(service="tests"),
            reporter=cast("MetricsReporterService", reporter),
            gateway_url=GATEWAY_URL,
            window_seconds=0.05,
            transport=httpx.MockTransport(handler=gateway),
        )

    return make


@pytest.fixture
def shooter() -> FakeShooter:
    """Shooter that only keeps the load it is given."""
    return FakeShooter()


@pytest.fixture
def lambda_handler(
    monkeypatch: pytest.MonkeyPatch,
    keys_picker: KeysPickerService,
    shooter: FakeShooter,
) -> Callable[..., Any]:
    """The handler with its module-level services swapped for the fakes."""
    monkeypatch.setattr(lambda_module, "keys_picker", keys_picker)
    monkeypatch.setattr(lambda_module, "shooter", shooter)

    return lambda_module.handler
