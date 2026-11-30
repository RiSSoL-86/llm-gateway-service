from typing import TYPE_CHECKING, final, override

from apps.api_keys.constants import SHOWN_PREFIX_LENGTH
from apps.api_keys.hashing import KeyHasher
from apps.api_keys.repository import ApiKeyRepository
from apps.common.services.base import BaseService

if TYPE_CHECKING:
    from apps.users.models import User


@final
class IssueKeyService(BaseService):
    """Give the user a new key, the old one stops working."""

    def __init__(self) -> None:
        """Take the key hashes in the database."""
        self.repository = ApiKeyRepository()

    @override
    async def execute(self, user: User) -> str:
        """Return the new key: shown once, only its hash is kept."""
        key = KeyHasher.generate()
        await self.repository.replace(
            user=user,
            key_hash=KeyHasher.hash(key=key),
            prefix=key[:SHOWN_PREFIX_LENGTH],
        )
        return key
