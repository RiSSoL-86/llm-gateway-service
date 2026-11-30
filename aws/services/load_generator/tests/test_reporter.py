import json
from typing import Any

import pytest
from aws_lambda_powertools import Logger, Metrics

from schemas import Outcome
from services import MetricsReporterService

WINDOW = [
    Outcome(status=200, latency_ms=100, ttft_ms=10),
    Outcome(status=200, latency_ms=300),
    Outcome(status=429, latency_ms=5),
    Outcome(status=None, latency_ms=60_000, error="ReadTimeout"),
]


def published(output: str) -> list[dict[str, Any]]:
    """The metric lines Powertools printed."""
    return [
        json.loads(line)
        for line in output.splitlines()
        if line.startswith('{"_aws"')
    ]


@pytest.fixture
def reporter() -> MetricsReporterService:
    """Reporter of one run, printing to the captured output."""
    metrics = Metrics(namespace="Tests")
    metrics.set_default_dimensions(Run="test-run")

    return MetricsReporterService(
        logger=Logger(service="tests"), metrics=metrics
    )


def test_a_window_holds_the_counts_and_every_answer_time(
    reporter: MetricsReporterService, capsys: pytest.CaptureFixture[str]
) -> None:
    reporter.execute(outcomes=WINDOW)

    [line] = published(output=capsys.readouterr().out)
    assert line["Requests"] == [4]
    assert line["Errors"] == [2]
    assert line["Latency"] == [100, 300]
    assert line["Ttft"] == [10]
    assert line["Run"] == "test-run"
    definitions = line["_aws"]["CloudWatchMetrics"][0]["Metrics"]
    assert all(metric["StorageResolution"] == 1 for metric in definitions)


def test_an_empty_window_is_zero_requests(
    reporter: MetricsReporterService, capsys: pytest.CaptureFixture[str]
) -> None:
    reporter.execute(outcomes=[])

    [line] = published(output=capsys.readouterr().out)
    assert line["Requests"] == [0]
    assert "Latency" not in line


def test_the_run_stays_for_the_next_window(
    reporter: MetricsReporterService, capsys: pytest.CaptureFixture[str]
) -> None:
    reporter.execute(outcomes=WINDOW)
    reporter.execute(outcomes=WINDOW)

    lines = published(output=capsys.readouterr().out)
    assert [line["Run"] for line in lines] == ["test-run", "test-run"]
