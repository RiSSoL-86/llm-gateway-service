import asyncio
import logging
from typing import final, override

from django.db import OperationalError
from psycopg_pool import PoolTimeout
from pydantic import ValidationError
from redis.exceptions import RedisError

from apps.api_keys.cache import KeyCache
from apps.api_keys.constants import KEY_PREFIX, MISS_MARK
from apps.api_keys.hashing import KeyHasher
from apps.api_keys.repository import ApiKeyRepository
from apps.api_keys.schemas import KeyUser
from apps.common.services.base import BaseService
from services.gateway_key.constants import (
    CACHE_UNAVAILABLE,
    DATABASE_ATTEMPTS,
    DATABASE_RETRY,
    DATABASE_RETRY_SECONDS,
)

logger = logging.getLogger(name=__name__)


@final
class FindKeyUserService(BaseService):
    """Find the user of a gateway key: Redis first, the database on a miss."""

    def __init__(self) -> None:
        """Take the key hashes in the database."""
        self.repository = ApiKeyRepository()

    @override
    async def execute(self, key: str) -> KeyUser | None:
        """Return the user of the key, None if unknown or blocked."""
        if not key.startswith(KEY_PREFIX):
            return None
        key_hash = KeyHasher.hash(key=key)
        cached = await self._cached(key_hash=key_hash)
        if cached == MISS_MARK:
            return None
        if cached is not None:
            try:
                return KeyUser.model_validate_json(json_data=cached)
            except ValidationError:
                # A value of an older format is read again from the database
                pass
        key_user = await self._from_database(key_hash=key_hash)
        await self._remember(key_hash=key_hash, key_user=key_user)
        return key_user

    async def _from_database(self, key_hash: str) -> KeyUser | None:
        """Look the key up, again after a short wait if Postgres refuses it."""
        for attempt in range(1, DATABASE_ATTEMPTS):
            try:
                return await self.repository.find_active_user(
                    key_hash=key_hash
                )
            except OperationalError as error:
                if isinstance(error.__cause__, PoolTimeout):
                    raise
                logger.warning(
                    msg=DATABASE_RETRY,
                    extra={
                        "fields": {
                            "attempt": attempt,
                            "error": type(error).__name__,
                        }
                    },
                )
                await asyncio.sleep(DATABASE_RETRY_SECONDS * attempt)
        return await self.repository.find_active_user(key_hash=key_hash)

    @classmethod
    async def _cached(cls, key_hash: str) -> str | None:
        try:
            return await KeyCache.get(key_hash=key_hash)
        except RedisError as error:
            cls._warn(error=error)
            return None

    @classmethod
    async def _remember(cls, key_hash: str, key_user: KeyUser | None) -> None:
        try:
            await KeyCache.remember(key_hash=key_hash, key_user=key_user)
        except RedisError as error:
            cls._warn(error=error)

    @staticmethod
    def _warn(error: RedisError) -> None:
        logger.warning(
            msg=CACHE_UNAVAILABLE,
            extra={"fields": {"error": type(error).__name__}},
        )
