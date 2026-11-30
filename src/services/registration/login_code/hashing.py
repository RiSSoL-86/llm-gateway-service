import hashlib
import hmac
from typing import final

from django.conf import settings
from django.utils.encoding import force_bytes


@final
class CodeHasher:
    """Hash login codes: Redis never holds a code itself."""

    @staticmethod
    def hash(email: str, code: str) -> str:
        """Return the HMAC of the code for this email."""
        return hmac.new(
            key=force_bytes(s=settings.SECRET_KEY),
            msg=f"{email}:{code}".encode(),
            digestmod=hashlib.sha256,
        ).hexdigest()

    @staticmethod
    def matches(stored: str, email: str, code: str) -> bool:
        """Compare in constant time: timing tells nothing about the code."""
        return hmac.compare_digest(
            stored, CodeHasher.hash(email=email, code=code)
        )
