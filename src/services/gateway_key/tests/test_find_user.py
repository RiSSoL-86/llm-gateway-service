import pytest
from django.db import OperationalError, connections
from psycopg_pool import PoolTimeout
from redis.exceptions import ConnectionError as RedisConnectionError

from apps.api_keys.cache import KeyCache
from apps.api_keys.constants import CACHE_KEY, MISS_MARK
from apps.api_keys.hashing import KeyHasher
from apps.api_keys.models import ApiKey
from apps.api_keys.repository import ApiKeyRepository
from apps.api_keys.schemas import KeyUser
from apps.users.models import User
from services.gateway_key.services import find_user
from services.gateway_key.services.find_user import FindKeyUserService

KEY = "sk-gw-some-key"


async def make_key(is_active: bool = True, is_load_test: bool = False) -> User:
    user = await User.objects.acreate(
        email="a@example.com", is_active=is_active, is_load_test=is_load_test
    )
    await ApiKey.objects.acreate(
        user=user, key_hash=KeyHasher.hash(key=KEY), prefix=KEY[:10]
    )
    return user


@pytest.mark.django_db(transaction=True)
async def test_finds_key_in_database_and_caches_it(redis) -> None:
    user = await make_key()

    key_user = await FindKeyUserService().execute(key=KEY)

    assert key_user == KeyUser(user_id=str(user.pk), is_load_test=False)
    cache_key = CACHE_KEY.format(key_hash=KeyHasher.hash(key=KEY))
    cached = await redis.get(name=cache_key)
    assert KeyUser.model_validate_json(json_data=cached) == key_user
    assert 0 < await redis.ttl(name=cache_key) <= 300


@pytest.mark.django_db(transaction=True)
async def test_marks_load_test_user() -> None:
    user = await make_key(is_load_test=True)

    first = await FindKeyUserService().execute(key=KEY)
    cached = await FindKeyUserService().execute(key=KEY)

    expected = KeyUser(user_id=str(user.pk), is_load_test=True)
    assert first == cached == expected


@pytest.mark.django_db(transaction=True)
async def test_caches_unknown_key_for_a_short_time(redis) -> None:
    assert await FindKeyUserService().execute(key=KEY) is None

    cache_key = CACHE_KEY.format(key_hash=KeyHasher.hash(key=KEY))
    assert await redis.get(name=cache_key) == MISS_MARK
    assert 0 < await redis.ttl(name=cache_key) <= 30


@pytest.mark.django_db(transaction=True)
async def test_replaces_cached_value_of_older_format(redis) -> None:
    user = await make_key()
    cache_key = CACHE_KEY.format(key_hash=KeyHasher.hash(key=KEY))
    await redis.set(name=cache_key, value=str(user.pk), ex=300)

    key_user = await FindKeyUserService().execute(key=KEY)

    assert key_user == KeyUser(user_id=str(user.pk), is_load_test=False)
    cached = await redis.get(name=cache_key)
    assert KeyUser.model_validate_json(json_data=cached) == key_user


@pytest.mark.django_db(transaction=True)
async def test_skips_blocked_user() -> None:
    await make_key(is_active=False)

    assert await FindKeyUserService().execute(key=KEY) is None


async def test_skips_foreign_key_without_redis(redis) -> None:
    assert await FindKeyUserService().execute(key="sk-or-v1-abc") is None
    assert await redis.dbsize() == 1


@pytest.mark.django_db(transaction=True)
async def test_uses_database_while_redis_is_down(monkeypatch, caplog) -> None:
    user = await make_key()

    async def down(*args, **kwargs) -> None:
        raise RedisConnectionError("down")

    monkeypatch.setattr(target=KeyCache, name="get", value=down)
    monkeypatch.setattr(target=KeyCache, name="remember", value=down)

    key_user = await FindKeyUserService().execute(key=KEY)

    assert key_user is not None
    assert key_user.user_id == str(user.pk)
    assert "Key cache unavailable" in caplog.text


def flaky_database(
    monkeypatch, failures: int, error: OperationalError | None = None
) -> list[int]:
    """The first lookups fail like a full database, the calls are counted."""
    calls: list[int] = []
    lookup = ApiKeyRepository.find_active_user

    async def find(key_hash: str) -> KeyUser | None:
        calls.append(1)
        if len(calls) <= failures:
            raise error or OperationalError("sorry, too many clients already")
        return await lookup(key_hash=key_hash)

    monkeypatch.setattr(
        target=find_user, name="DATABASE_RETRY_SECONDS", value=0
    )
    monkeypatch.setattr(
        target=ApiKeyRepository,
        name="find_active_user",
        value=staticmethod(find),
    )
    return calls


@pytest.mark.django_db(transaction=True)
async def test_retries_while_database_is_busy(monkeypatch, caplog) -> None:
    user = await make_key()
    calls = flaky_database(monkeypatch=monkeypatch, failures=2)

    key_user = await FindKeyUserService().execute(key=KEY)

    assert key_user == KeyUser(user_id=str(user.pk), is_load_test=False)
    assert len(calls) == 3
    assert "Key lookup retried" in caplog.text


@pytest.mark.django_db(transaction=True)
async def test_gives_up_after_the_last_try(monkeypatch) -> None:
    await make_key()
    calls = flaky_database(monkeypatch=monkeypatch, failures=3)

    with pytest.raises(OperationalError):
        await FindKeyUserService().execute(key=KEY)

    assert len(calls) == 3


@pytest.mark.django_db(transaction=True)
async def test_does_not_wait_again_for_a_full_pool(monkeypatch) -> None:
    await make_key()
    error = OperationalError("couldn't get a connection after 10.00 sec")
    error.__cause__ = PoolTimeout()
    calls = flaky_database(monkeypatch=monkeypatch, failures=1, error=error)

    with pytest.raises(OperationalError):
        await FindKeyUserService().execute(key=KEY)

    assert len(calls) == 1


@pytest.mark.django_db(transaction=True)
async def test_gives_the_connection_back_after_the_lookup(monkeypatch) -> None:
    await make_key()
    closed: list[int] = []
    monkeypatch.setattr(
        target=type(connections["default"]),
        name="close",
        value=lambda self: closed.append(1),
    )

    assert await FindKeyUserService().execute(key=KEY) is not None
    assert closed == [1]
