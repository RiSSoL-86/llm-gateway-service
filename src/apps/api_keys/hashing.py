import hashlib
import secrets
from typing import final

from apps.api_keys.constants import KEY_BYTES, KEY_PREFIX


@final
class KeyHasher:
    """Make gateway keys and the hashes they are stored and cached by."""

    @staticmethod
    def generate() -> str:
        """Return a new random gateway key."""
        return f"{KEY_PREFIX}{secrets.token_urlsafe(nbytes=KEY_BYTES)}"

    @staticmethod
    def hash(key: str) -> str:
        """Return the sha256 hex of the key: the key itself is never stored."""
        return hashlib.sha256(key.encode()).hexdigest()
