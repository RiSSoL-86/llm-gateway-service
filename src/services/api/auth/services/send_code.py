import logging
from typing import final, override

from apps.common.services.base import BaseService
from services.api.auth.constants import EMAIL_NOT_SENT, KEY_CODE_EMAIL
from services.api.auth.exceptions import (
    CodeNotSentError,
    CodeRecentlySentError,
    EmailLockedError,
    TooManyCodesError,
)
from services.api.auth.schemas import KeyCodeData, KeyCodeResponse
from services.registration.email.services.send import SendEmailService
from services.registration.login_code.constants import CODE_TTL
from services.registration.login_code.services.count_request import (
    CountCodeRequestService,
)
from services.registration.login_code.services.drop import DropLoginCodeService
from services.registration.login_code.services.issue import (
    IssueLoginCodeService,
)
from services.registration.login_code.services.locked import EmailLockedService

logger = logging.getLogger(name=__name__)


@final
class SendKeyCodeService(BaseService):
    """Email a one-time code: the key is given for it."""

    def __init__(self) -> None:
        """Take the code and email services."""
        self.email_locked = EmailLockedService()
        self.count_request = CountCodeRequestService()
        self.issue_code = IssueLoginCodeService()
        self.drop_code = DropLoginCodeService()
        self.send_email = SendEmailService()

    @override
    async def execute(self, email: str, ip: str) -> KeyCodeResponse:
        """Make the code and send it, a new one replaces the previous one."""
        email = email.lower()
        if await self.email_locked.execute(email=email):
            raise EmailLockedError
        if not await self.count_request.execute(ip=ip):
            raise TooManyCodesError
        code = await self.issue_code.execute(email=email)
        if code is None:
            raise CodeRecentlySentError
        try:
            await self.send_email.execute(
                template=KEY_CODE_EMAIL,
                recipients=[email],
                context={"code": code, "minutes": CODE_TTL // 60},
            )
        except Exception as error:
            logger.error(
                msg=EMAIL_NOT_SENT,
                extra={"fields": {"error": type(error).__name__}},
            )
            await self.drop_code.execute(email=email)
            raise CodeNotSentError from error
        return KeyCodeResponse(data=KeyCodeData(expires_in=CODE_TTL))
