import logging
from typing import final, override

from redis.exceptions import RedisError

from apps.api_keys.cache import KeyCache
from apps.api_keys.constants import KEY_PREFIX, MISS_MARK
from apps.api_keys.hashing import KeyHasher
from apps.api_keys.repository import ApiKeyRepository
from apps.common.services.base import BaseService
from services.gateway_key.constants import CACHE_UNAVAILABLE

logger = logging.getLogger(name=__name__)


@final
class FindKeyUserService(BaseService):
    """Find the user of a gateway key: Redis first, the database on a miss."""

    def __init__(self) -> None:
        """Take the key hashes in the database."""
        self.repository = ApiKeyRepository()

    @override
    async def execute(self, key: str) -> str | None:
        """Return the user id of the key, None if unknown or blocked."""
        if not key.startswith(KEY_PREFIX):
            return None
        key_hash = KeyHasher.hash(key=key)
        cached = await self._cached(key_hash=key_hash)
        if cached is not None:
            return None if cached == MISS_MARK else cached
        found = await self.repository.find_active_user_id(key_hash=key_hash)
        user_id = None if found is None else str(found)
        await self._remember(key_hash=key_hash, user_id=user_id)
        return user_id

    @classmethod
    async def _cached(cls, key_hash: str) -> str | None:
        try:
            return await KeyCache.get(key_hash=key_hash)
        except RedisError as error:
            cls._warn(error=error)
            return None

    @classmethod
    async def _remember(cls, key_hash: str, user_id: str | None) -> None:
        try:
            await KeyCache.remember(key_hash=key_hash, user_id=user_id)
        except RedisError as error:
            cls._warn(error=error)

    @staticmethod
    def _warn(error: RedisError) -> None:
        logger.warning(
            msg=CACHE_UNAVAILABLE,
            extra={"fields": {"error": type(error).__name__}},
        )
