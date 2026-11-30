import logging

import httpx
import pytest

from apps.api_keys.models import ApiKey
from apps.users.models import User
from services.api.auth.tests.helpers import (
    ask_code,
    ask_key,
    call_models,
    last_code,
    register,
)
from services.proxy.tests.helpers import metrics_line

pytestmark = pytest.mark.django_db(transaction=True)

INVALID_CODE = {"error": {"message": "Invalid or expired code", "code": 403}}


@pytest.fixture
def models(upstream):
    """Answer every OpenRouter request with an empty model list."""
    upstream.install(
        handler=lambda _: httpx.Response(status_code=200, json={"data": []})
    )
    return upstream


async def test_registers_new_email_and_key_works(models, caplog) -> None:
    caplog.set_level(level=logging.INFO)

    answer = await register(email="New@Example.com")

    assert set(answer) == {"key", "user_id"}
    assert answer["key"].startswith("sk-gw-")
    user = await User.objects.aget(email="new@example.com")
    assert answer["user_id"] == str(user.pk)
    assert not user.has_usable_password()
    api_key = await ApiKey.objects.aget(user=user)
    assert answer["key"] not in api_key.key_hash
    assert answer["key"].startswith(api_key.prefix)
    response = await call_models(key=answer["key"])
    assert response.status_code == 200
    assert metrics_line(caplog=caplog)["user_id"] == answer["user_id"]


async def test_key_works_from_cache_without_database(models) -> None:
    answer = await register(email="a@example.com")
    assert (await call_models(key=answer["key"])).status_code == 200

    await ApiKey.objects.all().aupdate(key_hash="0" * 64)

    assert (await call_models(key=answer["key"])).status_code == 200


async def test_rejects_wrong_code() -> None:
    await ask_code(email="a@example.com")
    code = last_code()
    wrong = "000000" if code != "000000" else "111111"

    response = await ask_key(email="a@example.com", code=wrong)

    assert response.status_code == 403
    assert response.json() == INVALID_CODE
    assert not await User.objects.filter(email="a@example.com").aexists()


async def test_drops_code_after_five_wrong_tries() -> None:
    await ask_code(email="a@example.com")
    code = last_code()
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        await ask_key(email="a@example.com", code=wrong)

    response = await ask_key(email="a@example.com", code=code)

    assert response.status_code == 403


async def test_counts_wrong_tries_of_email(redis) -> None:
    await ask_code(email="a@example.com")
    code = last_code()
    wrong = "000000" if code != "000000" else "111111"

    for _ in range(5):
        await ask_key(email="a@example.com", code=wrong)

    assert await redis.get("gw:code-fails:a@example.com") == "5"
    assert await redis.ttl("gw:code-fails:a@example.com") > 0


async def test_right_code_clears_wrong_tries(redis) -> None:
    await ask_code(email="a@example.com")
    code = last_code()
    wrong = "000000" if code != "000000" else "111111"
    await ask_key(email="a@example.com", code=wrong)

    assert (await ask_key(email="a@example.com", code=code)).status_code == 200

    assert await redis.get("gw:code-fails:a@example.com") is None


async def test_locks_email_after_many_wrong_codes(redis) -> None:
    for _ in range(4):
        await redis.delete("gw:code-sent:a@example.com")
        await ask_code(email="a@example.com")
        code = last_code()
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            await ask_key(email="a@example.com", code=wrong)
    await redis.delete("gw:code-sent:a@example.com")

    response = await ask_code(email="a@example.com")

    assert response.status_code == 429
    assert response.json()["error"]["message"] == (
        "Too many wrong codes, try again in an hour"
    )


async def test_locked_email_gets_no_key(redis) -> None:
    await ask_code(email="a@example.com")
    code = last_code()
    await redis.set("gw:code-fails:a@example.com", 20)

    response = await ask_key(email="a@example.com", code=code)

    assert response.status_code == 429
    assert not await User.objects.filter(email="a@example.com").aexists()


async def test_code_works_once() -> None:
    await ask_code(email="a@example.com")
    code = last_code()
    assert (await ask_key(email="a@example.com", code=code)).status_code == 200

    response = await ask_key(email="a@example.com", code=code)

    assert response.status_code == 403


async def test_rejects_code_of_other_email() -> None:
    await ask_code(email="a@example.com")

    response = await ask_key(email="b@example.com", code=last_code())

    assert response.status_code == 403


async def test_rejects_malformed_code() -> None:
    response = await ask_key(email="a@example.com", code="12ab")

    assert response.status_code == 400
    assert response.json()["error"]["message"].startswith("code: ")


async def test_new_key_replaces_old_one(models, redis) -> None:
    first = await register(email="a@example.com")
    assert (await call_models(key=first["key"])).status_code == 200
    await redis.delete("gw:code-sent:a@example.com")

    second = await register(email="a@example.com")

    assert second["user_id"] == first["user_id"]
    assert second["key"] != first["key"]
    assert await ApiKey.objects.acount() == 1
    assert (await call_models(key=first["key"])).status_code == 401
    assert (await call_models(key=second["key"])).status_code == 200


async def test_revoked_key_stops_at_once(models) -> None:
    answer = await register(email="a@example.com")
    assert (await call_models(key=answer["key"])).status_code == 200

    await (await ApiKey.objects.aget()).adelete()

    assert (await call_models(key=answer["key"])).status_code == 401


async def test_blocked_user_key_stops_at_once(models) -> None:
    answer = await register(email="a@example.com")
    assert (await call_models(key=answer["key"])).status_code == 200
    user = await User.objects.aget()

    user.is_active = False
    await user.asave(update_fields=["is_active"])

    assert (await call_models(key=answer["key"])).status_code == 401


async def test_blocked_user_gets_no_key(redis) -> None:
    await User.objects.acreate(email="a@example.com", is_active=False)
    await ask_code(email="a@example.com")

    response = await ask_key(email="a@example.com", code=last_code())

    assert response.status_code == 403
    assert response.json() == {
        "error": {"message": "User is blocked", "code": 403}
    }
    assert not await ApiKey.objects.aexists()


async def test_docs_describe_auth_endpoints() -> None:
    from django.test import AsyncClient
    from django.urls import reverse

    schema = (await AsyncClient().get(path=reverse("schema-json"))).json()

    keys = schema["paths"]["/api/v1/auth/keys"]["post"]
    assert {"200", "400", "403", "429"} <= set(keys["responses"])
    assert "security" not in keys or keys["security"] == []
    code = schema["paths"]["/api/v1/auth/keys/code"]["post"]
    assert {"200", "429", "502"} <= set(code["responses"])
