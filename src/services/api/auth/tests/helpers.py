import re

from django.core import mail
from django.test import AsyncClient
from django.urls import reverse

CODE_URL = reverse("api:auth:code")
KEYS_URL = reverse("api:auth:keys")
MODELS_URL = reverse("api:models:models")


async def ask_code(email: str) -> object:
    """Ask for a code to the email, return the response."""
    return await AsyncClient().post(
        path=CODE_URL, data={"email": email}, content_type="application/json"
    )


def last_code() -> str:
    """Return the code of the last email sent."""
    found = re.search(pattern=r"\b\d{6}\b", string=mail.outbox[-1].body)
    assert found is not None
    return found.group()


async def ask_key(email: str, code: str) -> object:
    """Trade the email and code for a key, return the response."""
    return await AsyncClient().post(
        path=KEYS_URL,
        data={"email": email, "code": code},
        content_type="application/json",
    )


async def register(email: str) -> dict[str, str]:
    """Go the whole way from the code to the key, return the key answer."""
    await ask_code(email=email)
    response = await ask_key(email=email, code=last_code())
    assert response.status_code == 200  # type: ignore[attr-defined]
    return response.json()  # type: ignore[attr-defined, no-any-return]


async def call_models(key: str) -> object:
    """Call a proxied endpoint with the key, return the response."""
    return await AsyncClient().get(
        path=MODELS_URL, headers={"Authorization": f"Bearer {key}"}
    )
