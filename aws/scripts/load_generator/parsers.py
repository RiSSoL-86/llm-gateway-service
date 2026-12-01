import json
import re
from collections import Counter
from datetime import UTC, datetime
from typing import Any

from constants import (
    INSIGHTS_TIME_FORMAT,
    OK_OUTCOME,
    OK_STATUS,
    RUN_ID_FORMAT,
    RUN_ID_PATTERN,
    WORKER_FINISHED,
)
from lgs_common.schemas import WorkerEvent
from schemas import GatewayStats, RunLog, WorkerTotals


def parse_run_start(run_id: str) -> datetime:
    """When the run was started, from its id; ValueError if not a run id."""
    if not re.fullmatch(pattern=RUN_ID_PATTERN, string=run_id):
        raise ValueError(f"not a run id: {run_id}")
    started = datetime.strptime(run_id.split("-")[0], RUN_ID_FORMAT)
    return started.replace(tzinfo=UTC)


def parse_insights_time(value: str) -> datetime:
    """A Logs Insights `@timestamp`, always in UTC."""
    return datetime.strptime(value, INSIGHTS_TIME_FORMAT).replace(tzinfo=UTC)


def parse_run_log(run_id: str, rows: list[dict[str, str]]) -> RunLog | None:
    """The run from its copies' event and totals lines, None if no copy."""
    events: list[WorkerEvent] = []
    started: list[datetime] = []
    totals: list[WorkerTotals] = []
    finished: list[datetime] = []
    for row in rows:
        line = _json(text=row.get("@message", ""))
        message = line.get("message")
        if isinstance(message, dict) and message.get("run_id") == run_id:
            events.append(WorkerEvent.model_validate(message))
            started.append(parse_insights_time(value=row["@timestamp"]))
        elif message == WORKER_FINISHED and line.get("run_id") == run_id:
            totals.append(WorkerTotals.model_validate(line.get("data")))
            finished.append(parse_insights_time(value=row["@timestamp"]))
    if not events:
        return None

    kinds: Counter[str] = Counter()
    for total in totals:
        kinds.update(total.kinds)
    return RunLog(
        run_id=run_id,
        started=min(started),
        finished=max(finished, default=None),
        workers_started=len(events),
        workers_finished=len(totals),
        clients=sum(event.concurrency for event in events),
        duration_seconds=events[0].duration_seconds,
        stream=events[0].stream,
        requests=sum(total.requests for total in totals),
        errors=sum(total.errors for total in totals),
        kinds=dict(kinds),
    )


def parse_gateway_stats(rows: list[dict[str, str]]) -> GatewayStats:
    """Counts by how the requests ended, tokens, overhead of 200 ok ones."""
    requests = 0
    prompt_tokens = 0
    completion_tokens = 0
    not_ok: dict[str, int] = {}
    ok: dict[str, str] = {}
    for row in rows:
        count = int(row.get("requests", "0"))
        requests += count
        prompt_tokens += int(_float(value=row.get("tokens_in")) or 0)
        completion_tokens += int(_float(value=row.get("tokens_out")) or 0)
        status = row.get("status", "no status")
        outcome = row.get("outcome", "")
        if status == OK_STATUS and outcome == OK_OUTCOME:
            ok = row
        else:
            not_ok[f"{status} {outcome}".strip()] = count
    return GatewayStats(
        requests=requests,
        not_ok=not_ok,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        overhead_p50_ms=_float(value=ok.get("overhead_p50")),
        overhead_p95_ms=_float(value=ok.get("overhead_p95")),
        overhead_max_ms=_float(value=ok.get("overhead_max")),
    )


def _json(text: str) -> dict[str, Any]:
    try:
        line = json.loads(text)
    except ValueError:
        return {}
    return line if isinstance(line, dict) else {}


def _float(value: str | None) -> float | None:
    return float(value) if value else None
