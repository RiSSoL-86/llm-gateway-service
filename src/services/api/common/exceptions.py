from http import HTTPStatus
from typing import Any, ClassVar, override

from dmr import APIError

from services.open_router.schemas import ErrorDetail, ErrorResponse


class GatewayAPIError(APIError[dict[str, Any]]):
    """Answer an error the way OpenRouter does: `error.message`, `.code`."""

    message: ClassVar[str]
    status: ClassVar[HTTPStatus]

    @override
    def __init__(self) -> None:
        """Build the error body from the class message and status."""
        error = ErrorDetail(message=self.message, code=int(self.status))
        super().__init__(
            ErrorResponse(error=error).model_dump(exclude_none=True),
            status_code=self.status,
        )
