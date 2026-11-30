from datetime import UTC, datetime

import pytest
from aws_lambda_powertools import Logger
from botocore.exceptions import ClientError
from botocore.stub import Stubber

from lgs_common.clients import LgsCloudWatchClient
from lgs_common.schemas import MetricQuery
from tests.payloads import INSTANCE_ID

START = datetime(2026, 11, 30, 10, 0, tzinfo=UTC)
END = datetime(2026, 11, 30, 10, 10, tzinfo=UTC)
QUERIES = [
    MetricQuery(
        id="cpu",
        namespace="AWS/EC2",
        name="CPUUtilization",
        dimensions={"InstanceId": INSTANCE_ID},
        stat="Maximum",
    ),
    MetricQuery(
        id="ttft",
        namespace="Test/LoadGenerator",
        name="Ttft",
        dimensions={"Run": "run-1", "service": "load-generator"},
        stat="p95",
    ),
]


def make_client() -> LgsCloudWatchClient:
    """A client on the stubbed CloudWatch."""
    return LgsCloudWatchClient(logger=Logger(service="tests"))


def test_the_values_come_by_the_query_id(cloudwatch_stub: Stubber) -> None:
    cloudwatch_stub.add_response(
        method="get_metric_data",
        service_response={
            "MetricDataResults": [
                {"Id": "cpu", "Values": [42.5]},
                {"Id": "ttft", "Values": []},
            ]
        },
        expected_params={
            "MetricDataQueries": [
                {
                    "Id": "cpu",
                    "MetricStat": {
                        "Metric": {
                            "Namespace": "AWS/EC2",
                            "MetricName": "CPUUtilization",
                            "Dimensions": [
                                {"Name": "InstanceId", "Value": INSTANCE_ID}
                            ],
                        },
                        "Period": 600,
                        "Stat": "Maximum",
                    },
                },
                {
                    "Id": "ttft",
                    "MetricStat": {
                        "Metric": {
                            "Namespace": "Test/LoadGenerator",
                            "MetricName": "Ttft",
                            "Dimensions": [
                                {"Name": "Run", "Value": "run-1"},
                                {"Name": "service", "Value": "load-generator"},
                            ],
                        },
                        "Period": 600,
                        "Stat": "p95",
                    },
                },
            ],
            "StartTime": START,
            "EndTime": END,
        },
    )

    values = make_client().get_statistics(
        queries=QUERIES, start=START, end=END, period_seconds=600
    )

    assert values == {"cpu": [42.5], "ttft": []}


def test_a_failed_read_is_logged_and_raises(
    cloudwatch_stub: Stubber, caplog: pytest.LogCaptureFixture
) -> None:
    cloudwatch_stub.add_client_error(
        method="get_metric_data", service_error_code="AccessDenied"
    )

    with pytest.raises(ClientError):
        make_client().get_statistics(
            queries=QUERIES, start=START, end=END, period_seconds=600
        )

    assert "Metric statistics read failed" in caplog.messages
