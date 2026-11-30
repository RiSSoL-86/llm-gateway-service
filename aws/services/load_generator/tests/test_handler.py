from collections.abc import Callable
from typing import Any

import pytest
from pydantic import ValidationError

from tests.payloads import SECRET_KEYS, STATS, Context, FakeShooter

EVENT = {"run_id": "test-run", "worker_index": 1, "concurrency": 2}


def test_the_worker_shoots_with_its_keys_and_answers_the_totals(
    lambda_handler: Callable[..., Any],
    shooter: FakeShooter,
    caplog: pytest.LogCaptureFixture,
) -> None:
    answer = lambda_handler(EVENT, Context())

    assert answer == STATS.model_dump(mode="json")
    [(event, keys)] = shooter.shot
    assert event.run_id == "test-run"
    assert keys == [SECRET_KEYS[2], SECRET_KEYS[0]]
    [finished] = [
        record
        for record in caplog.records
        if record.getMessage() == "Worker finished"
    ]
    assert finished.__dict__["data"]["requests"] == STATS.requests
    logged = str([record.__dict__ for record in caplog.records])
    assert all(key not in logged for key in SECRET_KEYS)


def test_a_wrong_event_shoots_nothing(
    lambda_handler: Callable[..., Any], shooter: FakeShooter
) -> None:
    with pytest.raises(ValidationError):
        lambda_handler({"worker_index": 0}, Context())

    assert shooter.shot == []
