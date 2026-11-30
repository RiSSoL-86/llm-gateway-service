import secrets
from typing import final, override

from apps.common.redis import RedisClient
from apps.common.services.base import BaseService
from services.registration.login_code.constants import (
    CODE_DIGITS,
    CODE_KEY,
    CODE_TTL,
    RESEND_AFTER,
    SENT_KEY,
)
from services.registration.login_code.hashing import CodeHasher


@final
class IssueLoginCodeService(BaseService):
    """Make a one-time code for the email, the previous one stops working."""

    @override
    async def execute(self, email: str) -> str | None:
        """Return the new code, None if one was sent a moment ago."""
        redis = RedisClient.get()
        sent = await redis.set(
            name=SENT_KEY.format(email=email),
            value=1,
            ex=RESEND_AFTER,
            nx=True,
        )
        if not sent:
            return None
        code = str(secrets.randbelow(10**CODE_DIGITS)).zfill(CODE_DIGITS)
        key = CODE_KEY.format(email=email)
        async with redis.pipeline(transaction=True) as pipe:
            pipe.delete(key)
            pipe.hset(
                name=key,
                mapping={
                    "hash": CodeHasher.hash(email=email, code=code),
                    "attempts": 0,
                },
            )
            pipe.expire(name=key, time=CODE_TTL)
            await pipe.execute()
        return code
