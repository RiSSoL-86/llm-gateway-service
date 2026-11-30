import logging
from typing import final

from redis.exceptions import RedisError

from apps.api_keys.constants import CACHE_KEY, MISS_MARK, MISS_TTL, USER_TTL
from apps.common.redis import RedisClient

logger = logging.getLogger(name=__name__)


@final
class KeyCache:
    """Keep key hash to user id in Redis: requests skip the database."""

    @staticmethod
    async def get(key_hash: str) -> str | None:
        """Return the cached user id, `MISS_MARK` or None if not cached."""
        value = await RedisClient.get().get(
            name=CACHE_KEY.format(key_hash=key_hash)
        )
        return None if value is None else str(value)

    @staticmethod
    async def remember(key_hash: str, user_id: str | None) -> None:
        """Cache the user id of the key, or that the key is unknown."""
        await RedisClient.get().set(
            name=CACHE_KEY.format(key_hash=key_hash),
            value=user_id or MISS_MARK,
            ex=USER_TTL if user_id else MISS_TTL,
        )

    @staticmethod
    def forget(key_hashes: list[str]) -> None:
        """Drop revoked keys at once, from the admin or a key reissue."""
        if not key_hashes:
            return
        try:
            RedisClient.get_sync().delete(
                *[
                    CACHE_KEY.format(key_hash=key_hash)
                    for key_hash in key_hashes
                ]
            )
        except RedisError as error:
            logger.warning(
                msg="Key cache not cleared",
                extra={"fields": {"error": type(error).__name__}},
            )
