from typing import final, override

from apps.common.services.base import BaseService
from apps.users.repository import UserRepository
from services.load_users.keys_file import KeysFile


@final
class DeleteLoadUsersService(BaseService):
    """Remove the load test users with their keys and the keys file."""

    def __init__(self) -> None:
        """Take the users and the keys file."""
        self.users = UserRepository()
        self.keys_file = KeysFile()

    @override
    async def execute(self, bucket: str, key: str) -> int:
        """Delete the keys file first, then the users; return how many."""
        await self.keys_file.delete(bucket=bucket, key=key)
        return await self.users.delete_load_users()
