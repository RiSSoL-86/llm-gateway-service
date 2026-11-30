from typing import final, override

from apps.common.redis import RedisClient
from apps.common.services.base import BaseService
from services.registration.login_code.constants import CODE_KEY, SENT_KEY


@final
class DropLoginCodeService(BaseService):
    """Drop the code of the email and let a new one be sent at once."""

    @override
    async def execute(self, email: str) -> None:
        """Forget the code, e.g. when its email could not be sent."""
        await RedisClient.get().delete(
            CODE_KEY.format(email=email), SENT_KEY.format(email=email)
        )
