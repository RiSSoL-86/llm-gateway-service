from collections.abc import Mapping
from http import HTTPMethod
from typing import TYPE_CHECKING, final, override

from django.conf import settings

from apps.common.services.base import BaseService
from services.open_router.client import OpenRouterClient
from services.open_router.constants import MOCK_KEY
from services.open_router.enums import Upstream

if TYPE_CHECKING:
    import httpx


@final
class OpenRouterRequestService(BaseService):
    """Send one request to an OpenRouter path with our real key."""

    @override
    async def execute(
        self,
        method: HTTPMethod,
        path: str,
        query: str,
        body: bytes,
        headers: Mapping[str, bytes],
        upstream: Upstream,
    ) -> httpx.Response:
        """Return the upstream response with its body not read yet."""
        client = OpenRouterClient.get(upstream=upstream)
        request = client.build_request(
            method=method,
            url=f"{path}?{query}" if query else path,
            content=body or None,
            # Ours go last: a client header never replaces our key
            headers={
                name.encode(): value
                for name, value in {
                    **headers,
                    **self._headers(upstream=upstream),
                }.items()
            },
        )
        return await client.send(request=request, stream=True)

    @staticmethod
    def _headers(upstream: Upstream) -> dict[str, bytes]:
        # The mock never sees the real key
        key: str = (
            MOCK_KEY
            if upstream == Upstream.MOCK
            else settings.OPENROUTER_API_KEY  # type: ignore[misc]
        )
        return {
            "Authorization": f"Bearer {key}".encode(),
            # Plain bytes: nothing to decompress, chunks go out as they come
            "Accept-Encoding": b"identity",
        }
