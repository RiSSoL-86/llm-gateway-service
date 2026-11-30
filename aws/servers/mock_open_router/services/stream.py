import asyncio
from collections.abc import AsyncIterator
from typing import final, override

from pydantic import BaseModel

from config import settings
from constants import PROCESSING_COMMENT, SSE_DONE
from lgs_common.services import BaseService
from schemas import AnswerPlan, Chunk, ChunkChoice, Delta, UsageChunk


@final
class StreamAnswerService(BaseService):
    """Streams an answer as server-sent events at the configured pace."""

    @override
    async def execute(self, plan: AnswerPlan) -> AsyncIterator[bytes]:
        """Yield the events: tokens, the finish, usage and `[DONE]`."""
        loop = asyncio.get_running_loop()
        yield PROCESSING_COMMENT
        first_token_at = loop.time() + settings.FIRST_TOKEN_SECONDS
        for index, token in enumerate(plan.tokens):
            # Paced from the first token: slow sends do not add up
            due = first_token_at + index / settings.TOKENS_PER_SECOND
            await asyncio.sleep(max(0.0, due - loop.time()))
            yield self._event(
                payload=self._chunk(
                    plan=plan, choice=ChunkChoice(delta=Delta(content=token))
                )
            )
        finish = ChunkChoice(
            delta=Delta(content=""),
            finish_reason="stop",
            native_finish_reason="stop",
        )
        yield self._event(payload=self._chunk(plan=plan, choice=finish))
        yield self._event(
            payload=UsageChunk(
                id=plan.id,
                model=plan.model,
                created=plan.created,
                usage=plan.usage,
            )
        )
        yield SSE_DONE

    @staticmethod
    def _chunk(plan: AnswerPlan, choice: ChunkChoice) -> Chunk:
        return Chunk(
            id=plan.id,
            model=plan.model,
            created=plan.created,
            choices=[choice],
        )

    @staticmethod
    def _event(payload: BaseModel) -> bytes:
        return b"data: " + payload.model_dump_json().encode() + b"\n\n"
