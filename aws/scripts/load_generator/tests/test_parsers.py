import json
from datetime import UTC, datetime

import pytest

from parsers import parse_gateway_stats, parse_run_log, parse_run_start
from tests.payloads import GATEWAY_ROWS, RUN_ID, RUN_ROWS, event_line


def test_the_start_comes_from_the_run_id() -> None:
    assert parse_run_start(run_id=RUN_ID) == datetime(
        2026, 10, 1, 10, 0, tzinfo=UTC
    )


@pytest.mark.parametrize(
    "run_id", ["20261001T100000", "latest", "20261001T100000-a1b2c3; drop"]
)
def test_anything_else_is_not_a_run_id(run_id: str) -> None:
    with pytest.raises(ValueError, match="not a run id"):
        parse_run_start(run_id=run_id)


def test_a_running_copy_has_no_end_yet() -> None:
    run = parse_run_log(run_id=RUN_ID, rows=RUN_ROWS[:-1])

    assert run is not None
    assert (run.workers_started, run.workers_finished) == (2, 1)
    assert run.finished == datetime(2026, 10, 1, 10, 5, 20, tzinfo=UTC)
    assert run.requests == 3000


def test_a_short_run_logged_before_the_ramp_still_reads() -> None:
    line = json.loads(event_line(RUN_ID, 0))
    line["message"]["duration_seconds"] = 20
    rows = [
        {"@timestamp": "2026-10-01 10:00:03.000", "@message": json.dumps(line)}
    ]

    run = parse_run_log(run_id=RUN_ID, rows=rows)

    assert run is not None
    assert run.duration_seconds == 20


def test_only_lines_of_the_run_count() -> None:
    assert parse_run_log(run_id=RUN_ID, rows=RUN_ROWS[2:4]) is None


def test_the_gateway_overhead_is_of_the_full_answers_only() -> None:
    stats = parse_gateway_stats(rows=list(reversed(GATEWAY_ROWS)))

    assert stats.overhead_p50_ms == 3.2
    assert stats.overhead_max_ms == 41.5


def test_tokens_of_all_requests_count() -> None:
    stats = parse_gateway_stats(rows=GATEWAY_ROWS)

    assert stats.requests == 5994
    assert (stats.prompt_tokens, stats.completion_tokens) == (341430, 1198000)


def test_no_gateway_rows_mean_no_overhead() -> None:
    stats = parse_gateway_stats(rows=[])

    assert (stats.requests, stats.prompt_tokens) == (0, 0)
    assert stats.overhead_p95_ms is None
