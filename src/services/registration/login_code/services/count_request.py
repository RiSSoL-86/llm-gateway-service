from typing import final, override

from apps.common.redis import RedisClient
from apps.common.services.base import BaseService
from services.registration.login_code.constants import (
    IP_KEY,
    IP_WINDOW,
    MAX_CODES_PER_IP,
)


@final
class CountCodeRequestService(BaseService):
    """Count code requests of an address within the window."""

    @override
    async def execute(self, ip: str) -> bool:
        """Count one more request, return True while within the limit."""
        key = IP_KEY.format(ip=ip)
        async with RedisClient.get().pipeline(transaction=True) as pipe:
            pipe.incr(name=key)
            pipe.expire(name=key, time=IP_WINDOW, nx=True)
            count, _ = await pipe.execute()
        return int(count) <= MAX_CODES_PER_IP
