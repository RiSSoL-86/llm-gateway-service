import asyncio
import time

import httpx

from lgs_common.schemas import WorkerEvent
from tests.conftest import MakeShooter
from tests.payloads import (
    SECRET_KEYS,
    STREAM,
    STREAM_CUT,
    FakeReporter,
    Gateway,
)


def make_event(stream: bool = False) -> WorkerEvent:
    """A load of a fifth of a second, a short pause between requests."""
    return WorkerEvent(
        run_id="test-run",
        worker_index=0,
        concurrency=len(SECRET_KEYS),
        stream=stream,
        pause_seconds=0.01,
        ramp_seconds=0,
    ).model_copy(update={"duration_seconds": 0.2})


def test_every_client_asks_with_its_own_key(
    make_shooter: MakeShooter, gateway: Gateway
) -> None:
    stats = make_shooter(gateway).execute(
        event=make_event(), keys=list(SECRET_KEYS)
    )

    assert stats.requests == len(gateway.requests) > len(SECRET_KEYS)
    assert stats.errors == 0
    assert stats.kinds == {"200": stats.requests}
    assert stats.latency_p50_ms is not None
    sent_keys = {
        request.headers["Authorization"] for request in gateway.requests
    }
    assert sent_keys == {f"Bearer {key}" for key in SECRET_KEYS}
    assert all(
        request.url == "https://gateway.test/api/v1/chat/completions"
        for request in gateway.requests
    )


def test_the_body_holds_the_prompt_and_the_shape(
    make_shooter: MakeShooter, gateway: Gateway
) -> None:
    make_shooter(gateway).execute(event=make_event(), keys=[SECRET_KEYS[0]])

    body = gateway.bodies[0]
    assert body["model"] == "openai/gpt-4o-mini"
    assert body["max_tokens"] == 200
    assert body["stream"] is False
    assert [message["role"] for message in body["messages"]] == [
        "system",
        "user",
    ]


def test_a_full_stream_times_the_first_token(
    make_shooter: MakeShooter,
) -> None:
    gateway = Gateway(content=STREAM)

    stats = make_shooter(gateway).execute(
        event=make_event(stream=True), keys=[SECRET_KEYS[0]]
    )

    assert stats.requests > 0
    assert stats.errors == 0
    assert stats.ttft_p50_ms is not None


def test_a_cut_stream_is_an_error(make_shooter: MakeShooter) -> None:
    gateway = Gateway(content=STREAM_CUT)

    stats = make_shooter(gateway).execute(
        event=make_event(stream=True), keys=[SECRET_KEYS[0]]
    )

    assert stats.errors == stats.requests > 0
    assert stats.kinds == {"StreamIncomplete": stats.requests}


def test_gateway_errors_are_counted_by_status(
    make_shooter: MakeShooter,
) -> None:
    gateway = Gateway(status=429, content='{"error": "rate limited"}')

    stats = make_shooter(gateway).execute(
        event=make_event(), keys=[SECRET_KEYS[0]]
    )

    assert stats.errors == stats.requests > 0
    assert stats.kinds == {"429": stats.requests}
    assert stats.latency_p50_ms is None


def test_no_answer_is_counted_by_the_error(
    make_shooter: MakeShooter,
) -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    shooter = make_shooter(Gateway())
    shooter._transport = httpx.MockTransport(handler=refuse)

    stats = shooter.execute(event=make_event(), keys=[SECRET_KEYS[0]])

    assert stats.requests > 0
    assert stats.kinds == {"ConnectError": stats.requests}


def test_the_windows_add_up_to_the_totals(
    make_shooter: MakeShooter, gateway: Gateway, reporter: FakeReporter
) -> None:
    stats = make_shooter(gateway).execute(
        event=make_event(), keys=list(SECRET_KEYS)
    )

    assert len(reporter.windows) >= 2
    assert sum(len(window) for window in reporter.windows) == stats.requests


def test_a_hanging_answer_is_dropped_after_the_deadline(
    make_shooter: MakeShooter,
) -> None:
    async def hang(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(5)
        return httpx.Response(status_code=200)

    shooter = make_shooter(Gateway())
    shooter._transport = httpx.MockTransport(handler=hang)
    shooter._drain_seconds = 0.1

    stats = shooter.execute(event=make_event(), keys=[SECRET_KEYS[0]])

    assert stats.requests == stats.errors == 1
    assert stats.kinds == {"DrainTimeout": 1}


def test_no_pause_runs_past_the_deadline(
    make_shooter: MakeShooter, gateway: Gateway
) -> None:
    event = make_event().model_copy(update={"pause_seconds": 5})

    started = time.perf_counter()
    make_shooter(gateway).execute(event=event, keys=[SECRET_KEYS[0]])

    assert time.perf_counter() - started < 1


def test_an_unexpected_failure_is_counted_not_raised(
    make_shooter: MakeShooter,
) -> None:
    def broken(request: httpx.Request) -> httpx.Response:
        raise RuntimeError("unexpected")

    shooter = make_shooter(Gateway())
    shooter._transport = httpx.MockTransport(handler=broken)

    stats = shooter.execute(event=make_event(), keys=[SECRET_KEYS[0]])

    assert stats.requests > 0
    assert stats.kinds == {"RuntimeError": stats.requests}


def test_clients_join_over_the_ramp(
    make_shooter: MakeShooter, gateway: Gateway
) -> None:
    # The second client of two joins halfway, after this short load is over
    event = make_event().model_copy(update={"ramp_seconds": 1})

    make_shooter(gateway).execute(event=event, keys=list(SECRET_KEYS[:2]))

    sent_keys = {
        request.headers["Authorization"] for request in gateway.requests
    }
    assert sent_keys == {f"Bearer {SECRET_KEYS[0]}"}
