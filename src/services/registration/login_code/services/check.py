from typing import TYPE_CHECKING, final, override

from apps.common.redis import RedisClient
from apps.common.services.base import BaseService
from services.registration.login_code.constants import (
    CODE_KEY,
    CODE_TTL,
    FAILS_KEY,
    FAILS_TTL,
    MAX_ATTEMPTS,
)
from services.registration.login_code.hashing import CodeHasher

if TYPE_CHECKING:
    from redis.asyncio import Redis


@final
class CheckLoginCodeService(BaseService):
    """Check the code of the email: a right one works once only."""

    @override
    async def execute(self, email: str, code: str) -> bool:
        """Return True and spend the code if it is right."""
        redis = RedisClient.get()
        key = CODE_KEY.format(email=email)
        async with redis.pipeline(transaction=True) as pipe:
            pipe.hget(name=key, key="hash")
            pipe.hincrby(name=key, key="attempts", amount=1)
            pipe.expire(name=key, time=CODE_TTL, nx=True)
            stored, attempts, _ = await pipe.execute()
        if stored is None or attempts > MAX_ATTEMPTS:
            await redis.delete(key)
            await self._count_fail(redis=redis, email=email)
            return False
        if not CodeHasher.matches(stored=stored, email=email, code=code):
            await self._count_fail(redis=redis, email=email)
            return False
        if not await redis.delete(key):
            return False
        await redis.delete(FAILS_KEY.format(email=email))
        return True

    @staticmethod
    async def _count_fail(redis: Redis, email: str) -> None:
        """Count a wrong try against the email across all its codes."""
        key = FAILS_KEY.format(email=email)
        async with redis.pipeline(transaction=True) as pipe:
            pipe.incr(name=key)
            pipe.expire(name=key, time=FAILS_TTL, nx=True)
            await pipe.execute()
