from typing import Any, override

from dmr import Controller
from dmr.errors import ErrorType
from dmr.plugins.pydantic import PydanticSerializer

from apps.api_keys.schemas import KeyUser
from services.api.common.auth import GatewayKeyAuth
from services.api.common.constants import KEY_USER_META
from services.api.common.endpoints import GatewayEndpoint
from services.open_router.schemas import ErrorDetail, ErrorResponse


class BaseController(Controller[PydanticSerializer]):
    """Base of every endpoint: errors in the OpenRouter format, any Accept."""

    endpoint_cls = GatewayEndpoint
    error_model = ErrorResponse

    @override
    def format_error(
        self,
        error: str | Exception,
        *,
        loc: str | list[str | int] | None = None,
        error_type: str | ErrorType | None = None,
    ) -> Any:
        """Put our own errors in the OpenAI format, like OpenRouter ones."""
        # The `*` is DMR's: an override keeps the signature of its parent
        formatted = super().format_error(
            error=error, loc=loc, error_type=error_type
        )
        details = (
            formatted.get("detail") if isinstance(formatted, dict) else None
        )
        messages = [
            self._message(detail=detail)
            for detail in details or []
            if isinstance(detail, dict)
        ]
        message = "; ".join(messages) or str(error)
        return ErrorResponse(error=ErrorDetail(message=message)).model_dump(
            exclude_none=True
        )

    @staticmethod
    def _message(detail: dict[str, Any]) -> str:
        # `loc` starts with the DMR component (`parsed_body`): not for clients
        field = ".".join(str(part) for part in detail.get("loc", [])[1:])
        message = str(detail.get("msg"))
        return f"{field}: {message}" if field else message


class GatewayController(BaseController):
    """Base of every OpenRouter endpoint we proxy: the gateway key needed."""

    auth = (GatewayKeyAuth(),)
    validate_responses = False

    @property
    def key_user(self) -> KeyUser:
        """Return the user of the gateway key, found by `auth`."""
        key_user: KeyUser = self.request.META[KEY_USER_META]
        return key_user

    @property
    def query(self) -> str:
        """Return the raw query string of the request."""
        return str(self.request.META.get("QUERY_STRING", ""))
