from typing import Literal

from pydantic import BaseModel

from constants import PROVIDER


class Usage(BaseModel):
    """Tokens and cost of an answer, as OpenRouter reports them."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost: float
    is_byok: bool = False


class Message(BaseModel):
    """The whole answer text of a non-streaming completion."""

    role: Literal["assistant"] = "assistant"
    content: str


class CompletionChoice(BaseModel):
    """The one choice of a non-streaming completion."""

    index: int = 0
    message: Message
    finish_reason: str = "stop"
    native_finish_reason: str = "stop"


class Completion(BaseModel):
    """A whole non-streaming answer."""

    id: str
    provider: str = PROVIDER
    model: str
    object: Literal["chat.completion"] = "chat.completion"
    created: int
    choices: list[CompletionChoice]
    usage: Usage


class Delta(BaseModel):
    """The next piece of a streamed answer."""

    role: Literal["assistant"] = "assistant"
    content: str


class ChunkChoice(BaseModel):
    """The one choice of a stream chunk."""

    index: int = 0
    delta: Delta
    finish_reason: str | None = None
    native_finish_reason: str | None = None


class Chunk(BaseModel):
    """One event of a streamed answer: a token or the finish."""

    id: str
    provider: str = PROVIDER
    model: str
    object: Literal["chat.completion.chunk"] = "chat.completion.chunk"
    created: int
    choices: list[ChunkChoice]


class UsageChunk(BaseModel):
    """The last event of a streamed answer: no choices, only usage."""

    id: str
    provider: str = PROVIDER
    model: str
    object: Literal["chat.completion.chunk"] = "chat.completion.chunk"
    created: int
    choices: list[ChunkChoice] = []
    usage: Usage
