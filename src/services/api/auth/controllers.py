from http import HTTPStatus
from typing import final

from dmr import Body, ResponseSpec, modify

from services.api.auth.schemas import (
    KeyCodeRequest,
    KeyCodeResponse,
    KeyRequest,
    KeyResponse,
)
from services.api.auth.services.create_key import CreateKeyService
from services.api.auth.services.send_code import SendKeyCodeService
from services.api.common.controllers import BaseController
from services.open_router.schemas import ErrorResponse


@final
class KeyCodeController(BaseController):
    """Serve `POST /api/v1/auth/keys/code`: a one-time code to the email."""

    auth = None

    @modify(
        status_code=HTTPStatus.OK,
        extra_responses=[
            ResponseSpec(
                return_type=ErrorResponse,
                status_code=HTTPStatus.TOO_MANY_REQUESTS,
            ),
            ResponseSpec(
                return_type=ErrorResponse, status_code=HTTPStatus.BAD_GATEWAY
            ),
        ],
        tags=["Auth"],
        summary="Email a one-time code, the API key is given for it",
    )
    async def post(self, parsed_body: Body[KeyCodeRequest]) -> KeyCodeResponse:
        """Take the email and give it to its service."""
        return await SendKeyCodeService().execute(
            email=parsed_body.email,
            ip=self.request.META.get("REMOTE_ADDR", ""),
        )


@final
class KeysController(BaseController):
    """Serve `POST /api/v1/auth/keys`: the key for the email and its code."""

    auth = None

    @modify(
        status_code=HTTPStatus.OK,
        extra_responses=[
            ResponseSpec(
                return_type=ErrorResponse, status_code=HTTPStatus.FORBIDDEN
            ),
            ResponseSpec(
                return_type=ErrorResponse,
                status_code=HTTPStatus.TOO_MANY_REQUESTS,
            ),
        ],
        tags=["Auth"],
        summary=(
            "Get the API key for the code, like OpenRouter: a new email "
            "registers, a known one gets a new key, the old one stops working"
        ),
    )
    async def post(self, parsed_body: Body[KeyRequest]) -> KeyResponse:
        """Take the email and code and give them to its service."""
        return await CreateKeyService().execute(
            email=parsed_body.email, code=parsed_body.code
        )
