from datetime import UTC, datetime

import pytest
from aws_lambda_powertools import Logger
from botocore.exceptions import ClientError
from botocore.stub import Stubber

from lgs_common.clients import LgsLogsClient
from lgs_common.exceptions import QueryFailedError
from tests.payloads import LOG_GROUP, QUERY, QUERY_ID

START = datetime(2026, 11, 30, 10, 0, 0, 500000, tzinfo=UTC)
END = datetime(2026, 11, 30, 10, 5, 0, 500000, tzinfo=UTC)


def make_client() -> LgsLogsClient:
    """A client on the stubbed Logs, polling without a pause."""
    return LgsLogsClient(logger=Logger(service="tests"), poll_seconds=0)


def queue_start(logs_stub: Stubber) -> None:
    """The query is accepted, the range widened to whole seconds."""
    logs_stub.add_response(
        method="start_query",
        service_response={"queryId": QUERY_ID},
        expected_params={
            "logGroupName": LOG_GROUP,
            "startTime": int(START.timestamp()),
            "endTime": int(END.timestamp()) + 1,
            "queryString": QUERY,
            "limit": 10000,
        },
    )


def test_the_rows_come_after_the_query_completes(logs_stub: Stubber) -> None:
    queue_start(logs_stub=logs_stub)
    logs_stub.add_response(
        method="get_query_results",
        service_response={"status": "Running", "results": []},
        expected_params={"queryId": QUERY_ID},
    )
    logs_stub.add_response(
        method="get_query_results",
        service_response={
            "status": "Complete",
            "results": [
                [
                    {"field": "status", "value": "200"},
                    {"field": "requests", "value": "12"},
                ],
                [{"field": "status"}, {"field": "requests", "value": "1"}],
            ],
        },
        expected_params={"queryId": QUERY_ID},
    )

    rows = make_client().run_query(
        log_group=LOG_GROUP, query=QUERY, start=START, end=END
    )

    assert rows == [{"status": "200", "requests": "12"}, {"requests": "1"}]


def test_a_query_ended_without_rows_raises(logs_stub: Stubber) -> None:
    queue_start(logs_stub=logs_stub)
    logs_stub.add_response(
        method="get_query_results",
        service_response={"status": "Timeout", "results": []},
    )

    with pytest.raises(QueryFailedError, match="Timeout"):
        make_client().run_query(
            log_group=LOG_GROUP, query=QUERY, start=START, end=END
        )


def test_a_refused_query_is_logged_and_raises(
    logs_stub: Stubber, caplog: pytest.LogCaptureFixture
) -> None:
    logs_stub.add_client_error(
        method="start_query", service_error_code="AccessDeniedException"
    )

    with pytest.raises(ClientError):
        make_client().run_query(
            log_group=LOG_GROUP, query=QUERY, start=START, end=END
        )

    assert "Logs query failed" in caplog.messages
