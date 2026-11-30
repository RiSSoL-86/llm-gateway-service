import asyncio
from typing import final, override

from config import settings
from lgs_common.services import BaseService
from schemas import AnswerPlan, Completion, CompletionChoice, Message


@final
class CompleteAnswerService(BaseService):
    """Gives a whole answer once it would be fully generated."""

    @override
    async def execute(self, plan: AnswerPlan) -> bytes:
        """Wait as long as the stream would take, return the JSON body."""
        await asyncio.sleep(
            settings.FIRST_TOKEN_SECONDS
            + len(plan.tokens) / settings.TOKENS_PER_SECOND
        )
        completion = Completion(
            id=plan.id,
            model=plan.model,
            created=plan.created,
            choices=[
                CompletionChoice(message=Message(content="".join(plan.tokens)))
            ],
            usage=plan.usage,
        )
        return completion.model_dump_json().encode()
