import asyncio
import logging
from typing import TYPE_CHECKING, final

import boto3
from django.conf import settings

from services.load_users.constants import KEYS_CONTENT_TYPE

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client

logger = logging.getLogger(name=__name__)


@final
class KeysFile:
    """The S3 file with the open keys the load generator sends with."""

    def __init__(self) -> None:
        """Take S3 of the server region, credentials of the server role."""
        self.client: S3Client = boto3.client(
            service_name="s3", region_name=settings.AWS_REGION
        )

    async def put(self, bucket: str, key: str, keys: list[str]) -> None:
        """Write the keys one per line, never logging them."""
        await asyncio.to_thread(
            self.client.put_object,
            Bucket=bucket,
            Key=key,
            Body="".join(f"{line}\n" for line in keys).encode(),
            ContentType=KEYS_CONTENT_TYPE,
        )
        logger.info(
            msg="Keys file written",
            extra={"fields": {"s3_bucket": bucket, "keys": len(keys)}},
        )

    async def delete(self, bucket: str, key: str) -> None:
        """Remove the file, fine if it is already gone."""
        await asyncio.to_thread(
            self.client.delete_object, Bucket=bucket, Key=key
        )
        logger.info(
            msg="Keys file deleted", extra={"fields": {"s3_bucket": bucket}}
        )
