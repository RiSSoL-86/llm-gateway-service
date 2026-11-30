from http import HTTPStatus
from typing import final

from services.api.common.exceptions import GatewayAPIError


@final
class CodeRecentlySentError(GatewayAPIError):
    """Report a code asked for again too soon."""

    message = "A code was sent a moment ago, try again in a minute"
    status = HTTPStatus.TOO_MANY_REQUESTS


@final
class CodeNotSentError(GatewayAPIError):
    """Report an email the mail service did not take."""

    message = "Could not send the code, try again later"
    status = HTTPStatus.BAD_GATEWAY


@final
class InvalidCodeError(GatewayAPIError):
    """Report a wrong, used or expired code."""

    message = "Invalid or expired code"
    status = HTTPStatus.FORBIDDEN


@final
class UserBlockedError(GatewayAPIError):
    """Report a blocked user asking for a key."""

    message = "User is blocked"
    status = HTTPStatus.FORBIDDEN


@final
class EmailLockedError(GatewayAPIError):
    """Report an email locked after too many wrong codes."""

    message = "Too many wrong codes, try again in an hour"
    status = HTTPStatus.TOO_MANY_REQUESTS


@final
class TooManyCodesError(GatewayAPIError):
    """Report too many codes asked from one address."""

    message = "Too many codes asked from this address, try again later"
    status = HTTPStatus.TOO_MANY_REQUESTS
