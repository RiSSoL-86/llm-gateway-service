from datetime import datetime
from typing import TYPE_CHECKING, final

import boto3
from aws_lambda_powertools import Logger
from botocore.exceptions import BotoCoreError, ClientError

from lgs_common.clients.base import BaseClient
from lgs_common.schemas import MetricQuery

if TYPE_CHECKING:
    from mypy_boto3_cloudwatch import CloudWatchClient
    from mypy_boto3_cloudwatch.type_defs import MetricDataQueryTypeDef


@final
class LgsCloudWatchClient(BaseClient):
    """Reads statistics of CloudWatch metrics."""

    def __init__(self, logger: Logger) -> None:
        super().__init__(logger=logger)
        self._client: CloudWatchClient = boto3.client("cloudwatch")

    def get_statistics(
        self,
        queries: list[MetricQuery],
        start: datetime,
        end: datetime,
        period_seconds: int,
    ) -> dict[str, list[float]]:
        """Values of every query over the time range, by the query id."""
        values: dict[str, list[float]] = {query.id: [] for query in queries}
        paginator = self._client.get_paginator("get_metric_data")
        try:
            for page in paginator.paginate(
                MetricDataQueries=[
                    self._query(query=query, period_seconds=period_seconds)
                    for query in queries
                ],
                StartTime=start,
                EndTime=end,
            ):
                for result in page["MetricDataResults"]:
                    values[result["Id"]].extend(result["Values"])
        except BotoCoreError, ClientError:
            self._logger.exception("Metric statistics read failed")
            raise

        return values

    @staticmethod
    def _query(
        query: MetricQuery, period_seconds: int
    ) -> MetricDataQueryTypeDef:
        return {
            "Id": query.id,
            "MetricStat": {
                "Metric": {
                    "Namespace": query.namespace,
                    "MetricName": query.name,
                    "Dimensions": [
                        {"Name": name, "Value": value}
                        for name, value in query.dimensions.items()
                    ],
                },
                "Period": period_seconds,
                "Stat": query.stat,
            },
        }
