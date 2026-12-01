from pydantic import BaseModel, Field

from constants import DEFAULT_MODEL


class ChatRequest(BaseModel):
    """The fields of a chat completion request the mock answers by."""

    model: str = DEFAULT_MODEL
    stream: bool = False
    max_tokens: int | None = Field(default=None, ge=1)
