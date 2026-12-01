import asyncio
import random
import time
from http import HTTPStatus
from typing import Any, final, override

import httpx
from aws_lambda_powertools import Logger

from constants import (
    CHAT_PATH,
    DRAIN_SECONDS,
    DRAIN_TIMEOUT,
    QUESTIONS,
    REQUEST_TIMEOUT,
    STREAM_DONE,
    STREAM_INCOMPLETE,
    SYSTEM_PROMPT,
    WINDOW_SECONDS,
)
from lgs_common.schemas import WorkerEvent
from lgs_common.services import BaseObservedService
from parsers import has_token
from schemas import Outcome, Stats
from services.reporter import MetricsReporterService
from utils import summarize


@final
class LoadShooterService(BaseObservedService):
    """Sends chat completions from every client until the time is up."""

    def __init__(
        self,
        logger: Logger,
        reporter: MetricsReporterService,
        gateway_url: str,
        window_seconds: float = WINDOW_SECONDS,
        drain_seconds: float = DRAIN_SECONDS,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(logger=logger)
        self._reporter = reporter
        self._gateway_url = gateway_url
        self._window_seconds = window_seconds
        self._drain_seconds = drain_seconds
        self._transport = transport

    @override
    def execute(self, event: WorkerEvent, keys: list[str]) -> Stats:
        """Run the load, one client per key, and answer with the totals."""
        outcomes = asyncio.run(self._run(event=event, keys=keys))

        return summarize(outcomes=outcomes)

    async def _run(self, event: WorkerEvent, keys: list[str]) -> list[Outcome]:
        """All clients, joining over the ramp, windows reported meanwhile."""
        outcomes: list[Outcome] = []
        done = asyncio.Event()
        deadline = asyncio.get_running_loop().time() + event.duration_seconds
        limits = httpx.Limits(
            max_connections=len(keys), max_keepalive_connections=len(keys)
        )
        async with httpx.AsyncClient(
            base_url=self._gateway_url,
            timeout=REQUEST_TIMEOUT,
            limits=limits,
            transport=self._transport,
        ) as client:
            reporting = asyncio.create_task(
                self._report(outcomes=outcomes, done=done)
            )
            await asyncio.gather(
                *(
                    self._shoot(
                        client=client,
                        key=key,
                        event=event,
                        deadline=deadline,
                        outcomes=outcomes,
                        delay=event.ramp_seconds * index / len(keys),
                    )
                    for index, key in enumerate(keys)
                )
            )
            done.set()
            await reporting

        return outcomes

    async def _shoot(
        self,
        client: httpx.AsyncClient,
        key: str,
        event: WorkerEvent,
        deadline: float,
        outcomes: list[Outcome],
        delay: float,
    ) -> None:
        """One client: joins after the delay, asks again after each answer."""
        loop = asyncio.get_running_loop()
        if delay > 0:
            await asyncio.sleep(delay)
        while loop.time() < deadline:
            started = time.perf_counter()
            try:
                async with asyncio.timeout_at(deadline + self._drain_seconds):
                    outcome = await self._request(
                        client=client, key=key, event=event
                    )
            except TimeoutError:
                outcomes.append(
                    Outcome(
                        status=None,
                        latency_ms=self._since(started=started),
                        error=DRAIN_TIMEOUT,
                    )
                )
                return
            outcomes.append(outcome)
            pause = min(event.pause_seconds, deadline - loop.time())
            if pause > 0:
                await asyncio.sleep(pause)

    async def _request(
        self, client: httpx.AsyncClient, key: str, event: WorkerEvent
    ) -> Outcome:
        """Ask one question and time it; any failure is just an outcome."""
        body: dict[str, Any] = {
            "model": event.model,
            "max_tokens": event.max_tokens,
            "stream": event.stream,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": random.choice(QUESTIONS)},
            ],
        }
        started = time.perf_counter()
        first_token: float | None = None
        finished = False
        try:
            async with client.stream(
                method="POST",
                url=CHAT_PATH,
                json=body,
                headers={"Authorization": f"Bearer {key}"},
            ) as response:
                async for line in response.aiter_lines():
                    if first_token is None and has_token(line=line):
                        first_token = time.perf_counter()
                    finished = finished or line == STREAM_DONE
        except Exception as error:
            return Outcome(
                status=None,
                latency_ms=self._since(started=started),
                error=type(error).__name__,
            )

        broken = (
            event.stream
            and response.status_code == HTTPStatus.OK
            and not finished
        )
        return Outcome(
            status=response.status_code,
            latency_ms=self._since(started=started),
            ttft_ms=(
                None if first_token is None else (first_token - started) * 1000
            ),
            error=STREAM_INCOMPLETE if broken else None,
        )

    async def _report(
        self, outcomes: list[Outcome], done: asyncio.Event
    ) -> None:
        """Every window's requests as metrics, the last part when done."""
        reported = 0
        while True:
            try:
                await asyncio.wait_for(
                    done.wait(), timeout=self._window_seconds
                )
                finished = True
            except TimeoutError:
                finished = False

            window = outcomes[reported:]
            reported += len(window)
            if window or not finished:
                self._reporter.execute(outcomes=window)
            if finished:
                return

    @staticmethod
    def _since(started: float) -> float:
        """Milliseconds passed from the start."""
        return (time.perf_counter() - started) * 1000
