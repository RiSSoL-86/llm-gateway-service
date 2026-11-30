from typing import final

from django.contrib.auth.hashers import make_password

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
