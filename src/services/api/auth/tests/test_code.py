from django.core import mail

from services.api.auth.tests.helpers import ask_code, last_code
from services.registration.email.services.send import SendEmailService


async def test_emails_code() -> None:
    response = await ask_code(email="New@Example.com")

    assert response.status_code == 200
    assert response.json() == {"data": {"expires_in": 600}}
    assert len(mail.outbox) == 1
    message = mail.outbox[0]
    assert message.to == ["new@example.com"]
    assert message.from_email == "noreply@gateway.test"
    code = last_code()
    assert code in message.subject
    assert code in message.alternatives[0].content


async def test_keeps_no_code_in_redis(redis) -> None:
    await ask_code(email="a@example.com")

    stored = await redis.hgetall(name="gw:code:a@example.com")
    assert stored["attempts"] == "0"
    assert last_code() not in stored["hash"]


async def test_rejects_second_code_in_a_minute() -> None:
    await ask_code(email="a@example.com")

    response = await ask_code(email="A@example.com")

    assert response.status_code == 429
    assert response.json() == {
        "error": {
            "message": "A code was sent a moment ago, try again in a minute",
            "code": 429,
        }
    }
    assert len(mail.outbox) == 1


async def test_rejects_bad_email() -> None:
    response = await ask_code(email="not-an-email")

    assert response.status_code == 400
    assert response.json()["error"]["message"].startswith("email: ")
    assert mail.outbox == []


async def test_limits_codes_per_address() -> None:
    for number in range(10):
        response = await ask_code(email=f"user{number}@example.com")
        assert response.status_code == 200

    response = await ask_code(email="other@example.com")

    assert response.status_code == 429
    assert response.json() == {
        "error": {
            "message": (
                "Too many codes asked from this address, try again later"
            ),
            "code": 429,
        }
    }
    assert len(mail.outbox) == 10


async def test_sends_no_code_to_locked_email(redis) -> None:
    await redis.set("gw:code-fails:a@example.com", 20)

    response = await ask_code(email="A@example.com")

    assert response.status_code == 429
    assert response.json()["error"]["message"] == (
        "Too many wrong codes, try again in an hour"
    )
    assert mail.outbox == []


async def test_lets_ask_again_when_email_failed(monkeypatch, caplog) -> None:
    async def fail(*args, **kwargs) -> None:
        raise ConnectionError("smtp of user@example.com is down")

    with monkeypatch.context() as patch:
        patch.setattr(target=SendEmailService, name="execute", value=fail)
        response = await ask_code(email="a@example.com")

    assert response.status_code == 502
    assert response.json()["error"]["code"] == 502
    assert "example.com" not in caplog.text
    assert (await ask_code(email="a@example.com")).status_code == 200
