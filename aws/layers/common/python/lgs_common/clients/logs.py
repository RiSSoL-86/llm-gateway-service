import math
import time
from datetime import datetime
from typing import TYPE_CHECKING, Final, final

import boto3
from aws_lambda_powertools import Logger
from botocore.exceptions import BotoCoreError, ClientError

from lgs_common.clients.base import BaseClient
from lgs_common.exceptions import QueryFailedError

if TYPE_CHECKING:
    from mypy_boto3_logs import CloudWatchLogsClient

RUNNING: Final = frozenset({"Scheduled", "Running"})
COMPLETE: Final = "Complete"
POLL_SECONDS: Final = 1.0
ROWS_LIMIT: Final = 10000


@final
class LgsLogsClient(BaseClient):
    """Runs Logs Insights queries and waits for their rows."""

    def __init__(
        self, logger: Logger, poll_seconds: float = POLL_SECONDS
    ) -> None:
        super().__init__(logger=logger)
        self._client: CloudWatchLogsClient = boto3.client("logs")
        self._poll_seconds = poll_seconds

    def run_query(
        self, log_group: str, query: str, start: datetime, end: datetime
    ) -> list[dict[str, str]]:
        """Rows of the query over the time range, field to value each."""
        try:
            query_id = self._client.start_query(
                logGroupName=log_group,
                startTime=math.floor(start.timestamp()),
                endTime=math.ceil(end.timestamp()),
                queryString=query,
                limit=ROWS_LIMIT,
            )["queryId"]
            response = self._client.get_query_results(queryId=query_id)
            while response["status"] in RUNNING:
                time.sleep(self._poll_seconds)
                response = self._client.get_query_results(queryId=query_id)
        except BotoCoreError, ClientError:
            self._logger.exception("Logs query failed", log_group=log_group)
            raise

        if response["status"] != COMPLETE:
            raise QueryFailedError(
                query_id=query_id, status=response["status"]
            )

        return [
            {
                field["field"]: field["value"]
                for field in row
                if "value" in field
            }
            for row in response["results"]
        ]
