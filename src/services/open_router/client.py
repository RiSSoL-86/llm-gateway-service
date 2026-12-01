from typing import ClassVar, final

import httpx
from django.conf import settings

from services.open_router.constants import KEEPALIVE_EXPIRY
from services.open_router.enums import Upstream


@final
class OpenRouterClient:
    """Hold one HTTP client per upstream the whole worker shares."""

    _clients: ClassVar[dict[Upstream, httpx.AsyncClient]] = {}

    @classmethod
    def get(
        cls, upstream: Upstream = Upstream.OPEN_ROUTER
    ) -> httpx.AsyncClient:
        """Return the shared client of the upstream, built on first call."""
        client = cls._clients.get(upstream)
        if client is None:
            client = cls._clients[upstream] = cls._build(upstream=upstream)
        return client

    @staticmethod
    def _build(upstream: Upstream) -> httpx.AsyncClient:
        # The real key is added per request, not here
        base_url: str = (
            settings.MOCK_OPEN_ROUTER_BASE_URL
            if upstream == Upstream.MOCK
            else settings.OPENROUTER_BASE_URL  # type: ignore[misc]
        )
        return httpx.AsyncClient(
            base_url=base_url,
            timeout=httpx.Timeout(
                connect=settings.UPSTREAM_CONNECT_TIMEOUT,  # type: ignore[misc]
                read=settings.UPSTREAM_READ_TIMEOUT,  # type: ignore[misc]
                write=settings.UPSTREAM_CONNECT_TIMEOUT,  # type: ignore[misc]
                pool=settings.UPSTREAM_CONNECT_TIMEOUT,  # type: ignore[misc]
            ),
            limits=httpx.Limits(
                max_connections=settings.UPSTREAM_MAX_CONNECTIONS,  # type: ignore[misc]
                max_keepalive_connections=settings.UPSTREAM_MAX_CONNECTIONS,  # type: ignore[misc]
                keepalive_expiry=KEEPALIVE_EXPIRY,
            ),
        )
