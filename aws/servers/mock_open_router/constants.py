from typing import Final

CHAT_COMPLETIONS_PATH: Final = "/api/v1/chat/completions"
EVENT_STREAM: Final = "text/event-stream"

PROVIDER: Final = "Mock"
DEFAULT_MODEL: Final = "mock/model"
GENERATION_ID_PREFIX: Final = "gen-mock-"
# Prompt tokens are guessed from the request size
BYTES_PER_TOKEN: Final = 4
# USD per token, close to a cheap real model: the cost is never zero
PROMPT_PRICE: Final = 0.0000001
COMPLETION_PRICE: Final = 0.0000004
COST_DIGITS: Final = 10

# OpenRouter's keep-alive comment, sent while the first token is awaited
PROCESSING_COMMENT: Final = b": OPENROUTER PROCESSING\n\n"
SSE_DONE: Final = b"data: [DONE]\n\n"
WORDS: Final = (
    "The",
    " gateway",
    " is",
    " under",
    " load",
    " and",
    " this",
    " answer",
    " comes",
    " from",
    " the",
    " mock",
    ".",
)
INVALID_REQUEST: Final = "Request body must be a JSON chat completion request"
