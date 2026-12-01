from pydantic import BaseModel

from schemas.answer import Usage


class AnswerPlan(BaseModel):
    """One answer decided in advance: its tokens and what it costs."""

    id: str
    model: str
    created: int
    tokens: list[str]
    usage: Usage
