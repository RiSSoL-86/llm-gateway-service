from typing import TYPE_CHECKING, final

from asgiref.sync import sync_to_async
from django.db import transaction

from apps.api_keys.models import ApiKey
from apps.common.repository import BaseRepository

if TYPE_CHECKING:
    from apps.users.models import User


@final
class ApiKeyRepository(BaseRepository[ApiKey, int]):
    """Read and write gateway key hashes."""

    model = ApiKey

    @staticmethod
    async def find_active_user_id(key_hash: str) -> int | None:
        """Return the user id of the key if the user is not blocked."""
        return await (
            ApiKey.objects.filter(key_hash=key_hash, user__is_active=True)
            .values_list("user_id", flat=True)
            .afirst()
        )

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
