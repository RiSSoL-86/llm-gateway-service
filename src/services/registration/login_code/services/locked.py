from typing import final, override

from apps.common.redis import RedisClient
from apps.common.services.base import BaseService
from services.registration.login_code.constants import FAILS_KEY, MAX_FAILS


@final
class EmailLockedService(BaseService):
    """Tell if the email had too many wrong codes lately."""

    @override
    async def execute(self, email: str) -> bool:
        """Return True while the email may not use codes."""
        fails = await RedisClient.get().get(name=FAILS_KEY.format(email=email))
        return int(fails or 0) >= MAX_FAILS
