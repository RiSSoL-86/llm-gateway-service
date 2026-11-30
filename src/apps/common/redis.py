from typing import ClassVar, final

from django.conf import settings
from redis import Redis
from redis.asyncio import Redis as AsyncRedis

from apps.common.constants import REDIS_TIMEOUT


@final
class RedisClient:
    """Hold the Redis clients the whole worker shares: async and sync."""

    _async: ClassVar[AsyncRedis | None] = None
    _sync: ClassVar[Redis | None] = None

    @classmethod
    def get(cls) -> AsyncRedis:
        """Return the shared async client, built on the first call."""
        if cls._async is None:
            cls._async = AsyncRedis.from_url(
                url=settings.REDIS_URL,  # type: ignore[misc]
                decode_responses=True,
                socket_timeout=REDIS_TIMEOUT,
                socket_connect_timeout=REDIS_TIMEOUT,
            )
        return cls._async

    @classmethod
    def get_sync(cls) -> Redis:
        """Return the shared sync client for the admin, built on first call."""
        if cls._sync is None:
            cls._sync = Redis.from_url(
                url=settings.REDIS_URL,  # type: ignore[misc]
                decode_responses=True,
                socket_timeout=REDIS_TIMEOUT,
                socket_connect_timeout=REDIS_TIMEOUT,
            )
        return cls._sync
