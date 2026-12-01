from typing import TYPE_CHECKING, final

from asgiref.sync import sync_to_async
from django.db import connection, transaction

from apps.api_keys.models import ApiKey
from apps.api_keys.schemas import KeyUser
from apps.common.repository import BaseRepository

if TYPE_CHECKING:
    from apps.users.models import User


@final
class ApiKeyRepository(BaseRepository[ApiKey, int]):
    """Read and write gateway key hashes."""

    model = ApiKey

    @staticmethod
    async def find_active_user(key_hash: str) -> KeyUser | None:
        """Return the user of the key if the user is not blocked."""
        return await sync_to_async(func=ApiKeyRepository._find_active_user)(
            key_hash=key_hash
        )

    @staticmethod
    def _find_active_user(key_hash: str) -> KeyUser | None:
        try:
            found = (
                ApiKey.objects.filter(key_hash=key_hash, user__is_active=True)
                .values_list("user_id", "user__is_load_test")
                .first()
            )
        finally:
            if not connection.in_atomic_block:
                connection.close()
        if found is None:
            return None
        user_id, is_load_test = found
        return KeyUser(user_id=str(user_id), is_load_test=is_load_test)

    @staticmethod
    async def replace(user: User, key_hash: str, prefix: str) -> ApiKey:
        """Revoke the key of the user and store the new one, all or nothing."""
        return await sync_to_async(func=ApiKeyRepository._replace)(
            user=user, key_hash=key_hash, prefix=prefix
        )

    @staticmethod
    def _replace(user: User, key_hash: str, prefix: str) -> ApiKey:
        with transaction.atomic():
            for old in ApiKey.objects.filter(user=user):
                old.delete()
            return ApiKey.objects.create(
                user=user, key_hash=key_hash, prefix=prefix
            )
