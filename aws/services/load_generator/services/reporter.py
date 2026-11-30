from typing import final, override

from aws_lambda_powertools import Logger, Metrics
from aws_lambda_powertools.metrics import MetricResolution, MetricUnit

from lgs_common.services import BaseObservedService
from schemas import Outcome


@final
class MetricsReporterService(BaseObservedService):
    """Publishes one window of the load as CloudWatch metrics."""

    def __init__(self, logger: Logger, metrics: Metrics) -> None:
        super().__init__(logger=logger)
        self._metrics = metrics

    @override
    def execute(self, outcomes: list[Outcome]) -> None:
        """Write the window's counts and the times of every full answer."""
        answered = [outcome for outcome in outcomes if outcome.ok]
        self._add(name="Requests", unit=MetricUnit.Count, value=len(outcomes))
        self._add(
            name="Errors",
            unit=MetricUnit.Count,
            value=len(outcomes) - len(answered),
        )
        for outcome in answered:
            self._add(
                name="Latency",
                unit=MetricUnit.Milliseconds,
                value=outcome.latency_ms,
            )
            if outcome.ttft_ms is not None:
                self._add(
                    name="Ttft",
                    unit=MetricUnit.Milliseconds,
                    value=outcome.ttft_ms,
                )
        self._metrics.flush_metrics()

    def _add(self, name: str, unit: MetricUnit, value: float) -> None:
        """Add one high resolution value, seen in 10 second periods."""
        self._metrics.add_metric(
            name=name,
            unit=unit,
            value=value,
            resolution=MetricResolution.High,
        )
