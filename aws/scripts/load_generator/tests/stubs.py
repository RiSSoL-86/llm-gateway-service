from datetime import UTC, datetime

from botocore.stub import ANY, Stubber

from tests.payloads import (
    GATEWAY_INSTANCE,
    GATEWAY_LOG_GROUP,
    GATEWAY_ROWS,
    LAMBDA_LOG_GROUP,
    METRIC_VALUES,
    MOCK_INSTANCE,
    MOCK_PATH,
    RUN_ROWS,
    SERVERS_PATH,
    insights_results,
)


def queue_query(
    logs: Stubber, log_group: str, rows: list[dict[str, str]]
) -> None:
    """One Logs Insights query on the log group, finished with the rows."""
    logs.add_response(
        method="start_query",
        service_response={"queryId": log_group},
        expected_params={
            "logGroupName": log_group,
            "startTime": ANY,
            "endTime": ANY,
            "queryString": ANY,
            "limit": ANY,
        },
    )
    logs.add_response(
        method="get_query_results",
        service_response=insights_results(rows=rows),
        expected_params={"queryId": log_group},
    )


def queue_report(stubs: dict[str, Stubber]) -> None:
    """Everything a finished run of two copies is reported from."""
    queue_query(logs=stubs["logs"], log_group=LAMBDA_LOG_GROUP, rows=RUN_ROWS)
    queue_query(
        logs=stubs["logs"], log_group=GATEWAY_LOG_GROUP, rows=GATEWAY_ROWS
    )
    stubs["ssm"].add_response(
        method="get_parameters_by_path",
        service_response={
            "Parameters": [
                {
                    "Name": f"{SERVERS_PATH}/1/instance-id",
                    "Value": GATEWAY_INSTANCE,
                },
                {"Name": f"{SERVERS_PATH}/1/host", "Value": "gw.test"},
            ]
        },
        expected_params={"Path": SERVERS_PATH, "Recursive": True},
    )
    stubs["ssm"].add_response(
        method="get_parameters_by_path",
        service_response={
            "Parameters": [
                {"Name": f"{MOCK_PATH}/instance-id", "Value": MOCK_INSTANCE},
            ]
        },
        expected_params={"Path": MOCK_PATH, "Recursive": True},
    )
    stubs["cloudwatch"].add_response(
        method="get_metric_data",
        service_response={
            "MetricDataResults": [
                {"Id": query_id, "Values": values}
                for query_id, values in METRIC_VALUES.items()
            ]
        },
        # The 5 minute periods from 10:00 the run ends inside of
        expected_params={
            "MetricDataQueries": ANY,
            "StartTime": datetime(2026, 10, 1, 10, 0, tzinfo=UTC),
            "EndTime": datetime(2026, 10, 1, 10, 10, tzinfo=UTC),
        },
    )
