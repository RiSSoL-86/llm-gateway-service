from typing import TYPE_CHECKING, Self, final, override

from dmr.exceptions import NotAuthenticatedError
from dmr.openapi.objects import SecurityRequirement, SecurityScheme
from dmr.security.base import AsyncAuth

from services.api.common.constants import (
    BEARER_SCHEME,
    INVALID_KEY,
    KEY_USER_META,
    SECURITY_SCHEME_NAME,
)
from services.gateway_key.services.find_user import FindKeyUserService

if TYPE_CHECKING:
    from django.http import HttpRequest
    from dmr.controller import Controller
    from dmr.endpoint import Endpoint
    from dmr.openapi.objects import Reference
    from dmr.serializer import BaseSerializer


@final
class GatewayKeyAuth(AsyncAuth):
    """Let in `Authorization: Bearer <key>` with a key of an active user."""

    __slots__ = ()

    @staticmethod
    def key_of(request: HttpRequest) -> str | None:
        """Return the gateway key in `Authorization`, None if not a bearer."""
        header = request.headers.get("Authorization", "")
        scheme, _, key = header.partition(" ")
        if scheme.lower() != BEARER_SCHEME or not key.strip():
            return None
        return key.strip()

    @override
    async def __call__(
        self,
        endpoint: Endpoint,
        controller: Controller[BaseSerializer],
    ) -> Self | None:
        """Let the request in only with a known key, keep its user."""
        key = self.key_of(request=controller.request)
        key_user = await FindKeyUserService().execute(key=key) if key else None
        if key_user is None:
            raise NotAuthenticatedError(msg=INVALID_KEY)
        controller.request.META[KEY_USER_META] = key_user
        return self

    @property
    @override
    def security_schemes(self) -> dict[str, SecurityScheme | Reference]:
        """Describe the Swagger `Authorize` button the gateway key goes in."""
        return {
            SECURITY_SCHEME_NAME: SecurityScheme(
                type="http",
                scheme=BEARER_SCHEME,
                description="Gateway key, the same way as an OpenRouter key",
            ),
        }

    @property
    @override
    def security_requirement(self) -> SecurityRequirement:
        """Require the gateway key on every endpoint."""
        return {SECURITY_SCHEME_NAME: []}

    @property
    @override
    def www_authenticate_challenge(self) -> str | None:
        """Tell clients to send a bearer token."""
        return "Bearer"
