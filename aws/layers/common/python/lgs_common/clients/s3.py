from typing import TYPE_CHECKING, final

import boto3
from aws_lambda_powertools import Logger
from botocore.exceptions import BotoCoreError, ClientError

from lgs_common.clients.base import BaseClient

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client


@final
class LgsS3Client(BaseClient):
    """Reads objects whose content never goes to the logs."""

    def __init__(self, logger: Logger) -> None:
        super().__init__(logger=logger)
        self._client: S3Client = boto3.client("s3")

    def get_object(self, bucket: str, key: str) -> bytes:
        """Read one object, logging only its size."""
        try:
            response = self._client.get_object(Bucket=bucket, Key=key)
            content = response["Body"].read()
        except BotoCoreError, ClientError:
            self._logger.exception(
                "S3 read failed", s3_bucket=bucket, s3_key=key
            )
            raise

        self._logger.info(
            "S3 object read", s3_bucket=bucket, s3_key=key, size=len(content)
        )

        return content
