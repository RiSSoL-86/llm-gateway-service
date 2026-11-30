import secrets
from datetime import UTC, datetime
from typing import final, override

from botocore.exceptions import BotoCoreError, ClientError

from constants import RUN_ID_FORMAT
from exceptions import StartFailedError
from lgs_common.clients import LgsLambdaClient
from lgs_common.schemas import LoadShape, WorkerEvent
from lgs_common.services import BaseService
from schemas import LoadRun, LoadTest


@final
class LoadStarterService(BaseService):
    """Starts the Lambda copies of one load test under a shared run id."""

    def __init__(
        self, lambda_client: LgsLambdaClient, function_name: str
    ) -> None:
        self._lambda_client = lambda_client
        self._function_name = function_name

    @override
    def execute(self, load: LoadTest) -> LoadRun:
        """Queue one Lambda run per copy the load asks for."""
        run_id = (
            f"{datetime.now(tz=UTC).strftime(RUN_ID_FORMAT)}"
            f"-{secrets.token_hex(nbytes=3)}"
        )
        shape = load.model_dump(include=set(LoadShape.model_fields))
        for worker_index in range(load.workers):
            worker = WorkerEvent(
                **shape, run_id=run_id, worker_index=worker_index
            )
            try:
                self._lambda_client.invoke_async(
                    function_name=self._function_name,
                    payload=worker.model_dump(mode="json"),
                )
            except (BotoCoreError, ClientError) as error:
                raise StartFailedError(
                    run_id=run_id, started=worker_index
                ) from error

        return LoadRun(
            run_id=run_id,
            workers=load.workers,
            clients=load.workers * load.concurrency,
        )
