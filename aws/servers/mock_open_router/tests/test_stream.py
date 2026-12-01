import asyncio

import pytest

from config import settings
from schemas import ChatRequest
from services import AnswerPlannerService, StreamAnswerService


def test_paces_first_token_and_the_rest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(target=settings, name="FIRST_TOKEN_SECONDS", value=0.1)
    monkeypatch.setattr(target=settings, name="TOKENS_PER_SECOND", value=50.0)
    plan = AnswerPlannerService().execute(
        chat=ChatRequest(max_tokens=3), prompt_bytes=40
    )

    async def times() -> list[float]:
        loop = asyncio.get_running_loop()
        started = loop.time()
        return [
            loop.time() - started
            async for _ in StreamAnswerService().execute(plan=plan)
        ]

    sent = asyncio.run(main=times())

    # Comment at once, tokens at 0.1, 0.12, 0.14 s, then the tail;
    # a timer may fire a clock tick early
    assert sent[0] < 0.05
    assert sent[1] >= 0.08
    assert sent[3] >= 0.12
    assert len(sent) == 3 + 4
