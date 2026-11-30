from typing import final, override

from apps.api_keys.constants import SHOWN_PREFIX_LENGTH
from apps.api_keys.hashing import KeyHasher
from apps.api_keys.models import ApiKey
from apps.common.services.base import BaseService
from apps.users.repository import UserRepository
from services.load_users.constants import LOAD_USER_EMAIL
from services.load_users.keys_file import KeysFile


@final
class CreateLoadUsersService(BaseService):
    """Replace the load test users: new users, new keys, new keys file."""

    def __init__(self) -> None:
        """Take the users and the keys file."""
        self.users = UserRepository()
        self.keys_file = KeysFile()

    @override
    async def execute(self, count: int, bucket: str, key: str) -> int:
        """Never leave a file with keys the database does not know."""
        keys = [KeyHasher.generate() for _ in range(count)]
        await self.keys_file.put(bucket=bucket, key=key, keys=keys)
        try:
            return await self.users.replace_load_users(
                api_keys={
                    LOAD_USER_EMAIL.format(number=number): ApiKey(
                        key_hash=KeyHasher.hash(key=gateway_key),
                        prefix=gateway_key[:SHOWN_PREFIX_LENGTH],
                    )
                    for number, gateway_key in enumerate(keys, start=1)
                }
            )
        except Exception:
            await self.keys_file.delete(bucket=bucket, key=key)
            raise
