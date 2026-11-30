from typing import final

from asgiref.sync import sync_to_async
from django.contrib.auth.hashers import make_password
from django.db import transaction

from apps.api_keys.models import ApiKey
from apps.common.repository import BaseRepository
from apps.users.models import User


@final
class UserRepository(BaseRepository[User, int]):
    """Read and write users."""

    model = User

    @staticmethod
    async def get_by_email(email: str) -> User | None:
        """Return the user of the email, any letter case, or None."""
        return await User.objects.filter(email__iexact=email).afirst()

    @staticmethod
    async def create_user(email: str) -> User:
        """Create a user who signs in by email codes, with no password."""
        user = User(email=email, password=make_password(password=None))
        return await UserRepository.create(instance=user)

    @staticmethod
    async def replace_load_users(api_keys: dict[str, ApiKey]) -> int:
        """Swap the load test users for new ones with keys, all or nothing."""
        return await sync_to_async(func=UserRepository._replace_load_users)(
            api_keys=api_keys
        )

    @staticmethod
    def _replace_load_users(api_keys: dict[str, ApiKey]) -> int:
        """Delete the old load test users, create the new ones and keys."""
        password = make_password(password=None)
        with transaction.atomic():
            User.objects.filter(is_load_test=True).delete()
            users = User.objects.bulk_create(
                objs=[
                    User(email=email, password=password, is_load_test=True)
                    for email in api_keys
                ]
            )
            for user, api_key in zip(users, api_keys.values(), strict=True):
                api_key.user = user
            ApiKey.objects.bulk_create(objs=api_keys.values())
        return len(users)

    @staticmethod
    async def delete_load_users() -> int:
        """Delete every load test user with its key, return how many."""
        _, deleted = await User.objects.filter(is_load_test=True).adelete()
        return deleted.get(User._meta.label, 0)
