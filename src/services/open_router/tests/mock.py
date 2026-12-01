from collections.abc import Callable
from typing import TYPE_CHECKING

import httpx

from services.open_router.client import OpenRouterClient
from services.open_router.enums import Upstream

if TYPE_CHECKING:
    import pytest

UPSTREAM_URL = "https://upstream.test/api/v1"
MOCK_URL = "http://mock.test/api/v1"

Handler = Callable[[httpx.Request], httpx.Response]


class MockOpenRouter(list[httpx.Request]):
    """OpenRouter and its load test mock: keeps the requests they got."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Take the monkeypatch the shared clients are swapped by."""
        super().__init__()
        self._monkeypatch = monkeypatch

    def install(self, handler: Handler) -> None:
        """Answer every upstream request with the handler."""

        def record(request: httpx.Request) -> httpx.Response:
            self.append(request)
            return handler(request)

        transport = httpx.MockTransport(handler=record)
        clients = {
            Upstream.OPEN_ROUTER: httpx.AsyncClient(
                base_url=UPSTREAM_URL, transport=transport
            ),
            Upstream.MOCK: httpx.AsyncClient(
                base_url=MOCK_URL, transport=transport
            ),
        }
        self._monkeypatch.setattr(
            target=OpenRouterClient, name="_clients", value=clients
        )
