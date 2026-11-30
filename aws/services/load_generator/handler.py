from typing import Any

from aws_lambda_powertools import Logger, Metrics
from aws_lambda_powertools.utilities.typing import LambdaContext

from config import settings
from lgs_common.clients import LgsS3Client
from lgs_common.schemas import WorkerEvent
from services import (
    KeysPickerService,
    LoadShooterService,
    MetricsReporterService,
)

logger = Logger(log_uncaught_exceptions=True, level=settings.LOG_LEVEL)
metrics = Metrics(namespace=settings.METRICS_NAMESPACE)

s3_client = LgsS3Client(logger=logger)

keys_picker = KeysPickerService(
    logger=logger,
    s3_client=s3_client,
    bucket=settings.KEYS_BUCKET,
    key=settings.KEYS_OBJECT,
)
reporter = MetricsReporterService(logger=logger, metrics=metrics)
shooter = LoadShooterService(
    logger=logger, reporter=reporter, gateway_url=settings.GATEWAY_URL
)


@logger.inject_lambda_context(log_event=True, clear_state=True)
def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    """Run this worker's share of the load and log its totals."""
    worker = WorkerEvent.model_validate(event)
    logger.append_keys(run_id=worker.run_id, worker_index=worker.worker_index)
    metrics.set_default_dimensions(Run=worker.run_id)

    keys = keys_picker.execute(
        worker_index=worker.worker_index, concurrency=worker.concurrency
    )
    stats = shooter.execute(event=worker, keys=keys)
    logger.info("Worker finished", data=stats.model_dump(mode="json"))

    return stats.model_dump(mode="json")
