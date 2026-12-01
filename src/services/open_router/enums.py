from enum import StrEnum
from typing import final


@final
class Upstream(StrEnum):
    """Tell where a proxied request goes."""

    OPEN_ROUTER = "open_router"
    # Load test users: the OpenRouter mock, never real money
    MOCK = "mock"
