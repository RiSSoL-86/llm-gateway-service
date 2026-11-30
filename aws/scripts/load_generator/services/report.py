import math
from datetime import UTC, datetime, timedelta
from typing import final, override

from constants import (
    CLIENT_METRICS,
    CLIENT_PERCENTILES,
    CPU_METRIC,
    CPU_NAMESPACE,
    CPU_STAT,
    GATEWAY_CPU_PREFIX,
    GATEWAY_QUERY,
    INSTANCE_ID_SUFFIX,
    METRIC_PERIOD_SECONDS,
    METRICS_SERVICE,
    MOCK_CPU,
    RUN_LOGS_SECONDS,
    RUN_QUERY,
)
from exceptions import RunNotFoundError
from lgs_common.clients import LgsCloudWatchClient, LgsLogsClient, LgsSsmClient
from lgs_common.schemas import MetricQuery
from lgs_common.services import BaseService
from parsers import parse_gateway_stats, parse_run_log, parse_run_start
from schemas import RunReport


@final
class LoadReportService(BaseService):
    """Collects one run from CloudWatch: load, answer times, errors, CPU."""

    def __init__(
        self,
        logs_client: LgsLogsClient,
        cloudwatch_client: LgsCloudWatchClient,
        ssm_client: LgsSsmClient,
        lambda_log_group: str,
        gateway_log_group: str,
        metrics_namespace: str,
        servers_path: str,
        mock_path: str,
    ) -> None:
        self._logs_client = logs_client
        self._cloudwatch_client = cloudwatch_client
        self._ssm_client = ssm_client
        self._lambda_log_group = lambda_log_group
        self._gateway_log_group = gateway_log_group
        self._metrics_namespace = metrics_namespace
        self._servers_path = servers_path
        self._mock_path = mock_path

    @override
    def execute(self, run_id: str) -> RunReport:
        """Report the run, partial while its copies still run."""
        started = parse_run_start(run_id=run_id)
        now = datetime.now(tz=UTC)
        latest_end = min(now, started + timedelta(seconds=RUN_LOGS_SECONDS))
        run = parse_run_log(
            run_id=run_id,
            rows=self._logs_client.run_query(
                log_group=self._lambda_log_group,
                query=RUN_QUERY.format(run_id=run_id),
                start=started,
                end=latest_end,
            ),
        )
        if run is None:
            raise RunNotFoundError(run_id=run_id)

        all_finished = run.workers_finished == run.workers_started
        end = run.finished if all_finished and run.finished else latest_end
        gateway = parse_gateway_stats(
            rows=self._logs_client.run_query(
                log_group=self._gateway_log_group,
                query=GATEWAY_QUERY,
                start=started,
                end=end,
            )
        )
        values = self._statistics(run_id=run_id, start=started, end=end)
        gateway_cpu = [
            value
            for query_id, found in values.items()
            if query_id.startswith(GATEWAY_CPU_PREFIX)
            for value in found
        ]
        return RunReport(
            run=run,
            ttft_p50_ms=self._first(values=values["ttft_p50"]),
            ttft_p95_ms=self._first(values=values["ttft_p95"]),
            latency_p50_ms=self._first(values=values["latency_p50"]),
            latency_p95_ms=self._first(values=values["latency_p95"]),
            gateway=gateway,
            gateway_cpu_max=max(gateway_cpu, default=None),
            mock_cpu_max=max(values.get(MOCK_CPU, []), default=None),
        )

    def _statistics(
        self, run_id: str, start: datetime, end: datetime
    ) -> dict[str, list[float]]:
        """Client times and CPU of the servers, one period over the run."""
        load = {"Run": run_id, "service": METRICS_SERVICE}
        queries = [
            MetricQuery(
                id=f"{name.lower()}_{stat}",
                namespace=self._metrics_namespace,
                name=name,
                dimensions=load,
                stat=stat,
            )
            for name in CLIENT_METRICS
            for stat in CLIENT_PERCENTILES
        ]
        gateway_ids = [
            value
            for name, value in self._ssm_client.get_parameters_by_path(
                path=self._servers_path
            ).items()
            if name.endswith(INSTANCE_ID_SUFFIX)
        ]
        queries += [
            self._cpu(query_id=f"{GATEWAY_CPU_PREFIX}{index}", instance_id=id_)
            for index, id_ in enumerate(gateway_ids)
        ]
        mock_id = self._ssm_client.get_parameters_by_path(
            path=self._mock_path
        ).get(f"{self._mock_path}{INSTANCE_ID_SUFFIX}")
        if mock_id:
            queries.append(self._cpu(query_id=MOCK_CPU, instance_id=mock_id))

        # One period from a 5 minute mark, the whole run inside it
        period_start = datetime.fromtimestamp(
            start.timestamp() // METRIC_PERIOD_SECONDS * METRIC_PERIOD_SECONDS,
            tz=UTC,
        )
        periods = max(
            math.ceil(
                (end - period_start).total_seconds() / METRIC_PERIOD_SECONDS
            ),
            1,
        )
        period_seconds = periods * METRIC_PERIOD_SECONDS
        return self._cloudwatch_client.get_statistics(
            queries=queries,
            start=period_start,
            end=period_start + timedelta(seconds=period_seconds),
            period_seconds=period_seconds,
        )

    @staticmethod
    def _cpu(query_id: str, instance_id: str) -> MetricQuery:
        return MetricQuery(
            id=query_id,
            namespace=CPU_NAMESPACE,
            name=CPU_METRIC,
            dimensions={"InstanceId": instance_id},
            stat=CPU_STAT,
        )

    @staticmethod
    def _first(values: list[float]) -> float | None:
        return values[0] if values else None
