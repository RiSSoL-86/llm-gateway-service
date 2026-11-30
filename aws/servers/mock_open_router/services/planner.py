import time
import uuid
from itertools import cycle, islice
from typing import final, override

from config import settings
from constants import (
    BYTES_PER_TOKEN,
    COMPLETION_PRICE,
    COST_DIGITS,
    GENERATION_ID_PREFIX,
    PROMPT_PRICE,
    WORDS,
)
from lgs_common.services import BaseService
from schemas import AnswerPlan, ChatRequest, Usage


@final
class AnswerPlannerService(BaseService):
    """Decides the answer to a request before it is sent."""

    @override
    def execute(self, chat: ChatRequest, prompt_bytes: int) -> AnswerPlan:
        """Return the tokens of the answer and its usage."""
        count = settings.ANSWER_TOKENS
        if chat.max_tokens is not None:
            count = min(count, chat.max_tokens)
        prompt_tokens = max(1, prompt_bytes // BYTES_PER_TOKEN)
        cost = prompt_tokens * PROMPT_PRICE + count * COMPLETION_PRICE
        return AnswerPlan(
            id=f"{GENERATION_ID_PREFIX}{uuid.uuid4().hex}",
            model=chat.model,
            created=int(time.time()),
            tokens=list(islice(cycle(WORDS), count)),
            usage=Usage(
                prompt_tokens=prompt_tokens,
                completion_tokens=count,
                total_tokens=prompt_tokens + count,
                cost=round(cost, COST_DIGITS),
            ),
        )
