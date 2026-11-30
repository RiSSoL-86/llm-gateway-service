import json
from typing import TYPE_CHECKING, Any, final

import boto3
from aws_lambda_powertools import Logger
from botocore.exceptions import BotoCoreError, ClientError

from lgs_common.clients.base import BaseClient

if TYPE_CHECKING:
    from mypy_boto3_lambda import LambdaClient


@final
class LgsLambdaClient(BaseClient):
    """Starts a Lambda without waiting for its answer."""

    def __init__(self, logger: Logger) -> None:
        super().__init__(logger=logger)
        self._client: LambdaClient = boto3.client("lambda")

    def invoke_async(
        self, function_name: str, payload: dict[str, Any]
    ) -> None:
        """Queue one run of the Lambda with the payload."""
        try:
            response = self._client.invoke(
                FunctionName=function_name,
                InvocationType="Event",
                Payload=json.dumps(payload).encode(),
            )
        except BotoCoreError, ClientError:
            self._logger.exception(
                "Lambda invoke failed",
                function_name=function_name,
                data=payload,
            )
            raise

        self._logger.info(
            "Lambda invoked",
            function_name=function_name,
            status_code=response["StatusCode"],
            data=payload,
        )
