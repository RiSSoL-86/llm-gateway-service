from typing import final, override

from aws_lambda_powertools import Logger

from exceptions import NoKeysError
from lgs_common.clients import LgsS3Client
from lgs_common.services import BaseObservedService


@final
class KeysPickerService(BaseObservedService):
    """Picks the gateway keys the clients of one worker send with."""

    def __init__(
        self, logger: Logger, s3_client: LgsS3Client, bucket: str, key: str
    ) -> None:
        super().__init__(logger=logger)
        self._s3_client = s3_client
        self._bucket = bucket
        self._key = key

    @override
    def execute(self, worker_index: int, concurrency: int) -> list[str]:
        """One key per client, worker after worker, around the list again."""
        content = self._s3_client.get_object(
            bucket=self._bucket, key=self._key
        )
        keys = [
            line.strip()
            for line in content.decode(encoding="utf-8-sig").splitlines()
        ]
        keys = [key for key in keys if key]
        if not keys:
            raise NoKeysError(f"No keys in s3://{self._bucket}/{self._key}")

        first = worker_index * concurrency
        picked = [
            keys[(first + client) % len(keys)] for client in range(concurrency)
        ]
        self._logger.info(
            "Keys picked",
            keys_total=len(keys),
            clients=concurrency,
            distinct_keys=len(set(picked)),
        )

        return picked
