import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from apps.api_keys.cache import KeyCache
from apps.api_keys.constants import CACHE_KEY, MISS_MARK
from apps.api_keys.hashing import KeyHasher
from apps.api_keys.models import ApiKey
from apps.users.models import User
from services.gateway_key.services.find_user import FindKeyUserService

KEY = "sk-gw-some-key"


async def make_key(is_active: bool = True) -> User:
    user = await User.objects.acreate(
        email="a@example.com", is_active=is_active
    )
    await ApiKey.objects.acreate(
        user=user, key_hash=KeyHasher.hash(key=KEY), prefix=KEY[:10]
    )
    return user


@pytest.mark.django_db(transaction=True)
async def test_finds_key_in_database_and_caches_it(redis) -> None:
    user = await make_key()

    user_id = await FindKeyUserService().execute(key=KEY)

    assert user_id == str(user.pk)
    cache_key = CACHE_KEY.format(key_hash=KeyHasher.hash(key=KEY))
    assert await redis.get(name=cache_key) == str(user.pk)
    assert 0 < await redis.ttl(name=cache_key) <= 300


@pytest.mark.django_db(transaction=True)
async def test_caches_unknown_key_for_a_short_time(redis) -> None:
    assert await FindKeyUserService().execute(key=KEY) is None

    cache_key = CACHE_KEY.format(key_hash=KeyHasher.hash(key=KEY))
    assert await redis.get(name=cache_key) == MISS_MARK
    assert 0 < await redis.ttl(name=cache_key) <= 30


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

    assert await FindKeyUserService().execute(key=KEY) == str(user.pk)
    assert "Key cache unavailable" in caplog.text
