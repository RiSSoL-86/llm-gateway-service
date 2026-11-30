from typing import final, override

from apps.common.services.base import BaseService
from apps.users.repository import UserRepository
from services.api.auth.exceptions import (
    EmailLockedError,
    InvalidCodeError,
    UserBlockedError,
)
from services.api.auth.schemas import KeyResponse
from services.gateway_key.services.issue import IssueKeyService
from services.registration.login_code.services.check import (
    CheckLoginCodeService,
)
from services.registration.login_code.services.locked import EmailLockedService


@final
class CreateKeyService(BaseService):
    """Give the key for a right code: a new user, or a new key for the old."""

    def __init__(self) -> None:
        """Take the code, user and key services."""
        self.email_locked = EmailLockedService()
        self.check_code = CheckLoginCodeService()
        self.users = UserRepository()
        self.issue_key = IssueKeyService()

    @override
    async def execute(self, email: str, code: str) -> KeyResponse:
        """Check the code, register the email if new, issue its one key."""
        email = email.lower()
        if await self.email_locked.execute(email=email):
            raise EmailLockedError
        if not await self.check_code.execute(email=email, code=code):
            raise InvalidCodeError
        user = await self.users.get_by_email(email=email)
        if user is None:
            user = await self.users.create_user(email=email)
        if not user.is_active:
            raise UserBlockedError
        key = await self.issue_key.execute(user=user)
        return KeyResponse(key=key, user_id=str(user.pk))
