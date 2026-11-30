import fakeredis
import pytest
from fakeredis import FakeAsyncRedis, FakeServer

from apps.api_keys.constants import CACHE_KEY, USER_TTL
from apps.api_keys.hashing import KeyHasher
from apps.api_keys.schemas import KeyUser
from apps.common.redis import RedisClient
from services.api.common.tests.constants import TEST_KEY, TEST_USER_ID
from services.open_router.tests.mock import MockOpenRouter


@pytest.fixture(autouse=True)
def _static_root(settings, tmp_path):
    """Keep test runs away from the collected static files."""
    settings.STATIC_ROOT = tmp_path


@pytest.fixture(autouse=True)
def redis(monkeypatch: pytest.MonkeyPatch) -> FakeAsyncRedis:
    """Swap Redis for an in-memory one, the test key already cached."""
    server = FakeServer()
    async_client = FakeAsyncRedis(server=server, decode_responses=True)
    sync_client = fakeredis.FakeRedis(server=server, decode_responses=True)
    monkeypatch.setattr(target=RedisClient, name="_async", value=async_client)
    monkeypatch.setattr(target=RedisClient, name="_sync", value=sync_client)
    sync_client.set(
        name=CACHE_KEY.format(key_hash=KeyHasher.hash(key=TEST_KEY)),
        value=KeyUser(user_id=TEST_USER_ID).model_dump_json(),
        ex=USER_TTL,
    )
    return async_client


@pytest.fixture
def upstream(monkeypatch: pytest.MonkeyPatch) -> MockOpenRouter:
    """Swap OpenRouter for a mock."""
    return MockOpenRouter(monkeypatch=monkeypatch)
