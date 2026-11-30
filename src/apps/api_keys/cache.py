import logging
from typing import TYPE_CHECKING, final

from redis.exceptions import RedisError

from apps.api_keys.constants import CACHE_KEY, MISS_MARK, MISS_TTL, USER_TTL
from apps.common.redis import RedisClient

if TYPE_CHECKING:
    from apps.api_keys.schemas import KeyUser

logger = logging.getLogger(name=__name__)


@final
class KeyCache:
    """Keep key hash to key user in Redis: requests skip the database."""

    @staticmethod
    async def get(key_hash: str) -> str | None:
        """Return the cached key user JSON, `MISS_MARK` or None."""
        value = await RedisClient.get().get(
            name=CACHE_KEY.format(key_hash=key_hash)
        )
        return None if value is None else str(value)

    @staticmethod
    async def remember(key_hash: str, key_user: KeyUser | None) -> None:
        """Cache the user of the key, or that the key is unknown."""
        await RedisClient.get().set(
            name=CACHE_KEY.format(key_hash=key_hash),
            value=(
                MISS_MARK if key_user is None else key_user.model_dump_json()
            ),
            ex=MISS_TTL if key_user is None else USER_TTL,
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
