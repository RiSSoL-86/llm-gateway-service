import pytest

from apps.api_keys.hashing import KeyHasher
from apps.api_keys.models import ApiKey
from apps.users.models import User
from services.load_users.services.create import CreateLoadUsersService
from services.load_users.services.delete import DeleteLoadUsersService
from services.load_users.tests.helpers import BUCKET, KEY, FakeKeysFile


def make_create(keys_file: FakeKeysFile) -> CreateLoadUsersService:
    service = CreateLoadUsersService()
    service.keys_file = keys_file  # type: ignore[assignment]
    return service


def make_delete(keys_file: FakeKeysFile) -> DeleteLoadUsersService:
    service = DeleteLoadUsersService()
    service.keys_file = keys_file  # type: ignore[assignment]
    return service


@pytest.mark.django_db(transaction=True)
async def test_every_user_gets_a_key_kept_only_in_the_file() -> None:
    keys_file = FakeKeysFile()

    created = await make_create(keys_file).execute(
        count=3, bucket=BUCKET, key=KEY
    )

    assert created == 3
    keys = keys_file.files[BUCKET, KEY]
    assert len(set(keys)) == 3
    emails = [
        user.email
        async for user in User.objects.filter(is_load_test=True).order_by(
            "email"
        )
    ]
    assert emails == [
        "load-00001@load.test",
        "load-00002@load.test",
        "load-00003@load.test",
    ]
    hashes = {
        api_key.key_hash
        async for api_key in ApiKey.objects.filter(user__is_load_test=True)
    }
    assert hashes == {KeyHasher.hash(key=key) for key in keys}


@pytest.mark.django_db(transaction=True)
async def test_a_new_set_replaces_the_old_one() -> None:
    keys_file = FakeKeysFile()
    service = make_create(keys_file)

    await service.execute(count=3, bucket=BUCKET, key=KEY)
    first_keys = keys_file.files[BUCKET, KEY]
    await service.execute(count=2, bucket=BUCKET, key=KEY)

    assert await User.objects.filter(is_load_test=True).acount() == 2
    assert await ApiKey.objects.acount() == 2
    assert not set(first_keys) & set(keys_file.files[BUCKET, KEY])


@pytest.mark.django_db(transaction=True)
async def test_a_refused_keys_file_keeps_the_old_users() -> None:
    keys_file = FakeKeysFile()
    service = make_create(keys_file)
    await service.execute(count=2, bucket=BUCKET, key=KEY)
    old_hashes = {api_key.key_hash async for api_key in ApiKey.objects.all()}
    keys_file.refused = True

    with pytest.raises(PermissionError):
        await service.execute(count=3, bucket=BUCKET, key=KEY)

    assert await User.objects.filter(is_load_test=True).acount() == 2
    assert {
        api_key.key_hash async for api_key in ApiKey.objects.all()
    } == old_hashes
    assert {
        KeyHasher.hash(key=key) for key in keys_file.files[BUCKET, KEY]
    } == old_hashes


@pytest.mark.django_db(transaction=True)
async def test_a_failed_database_removes_the_new_keys_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    keys_file = FakeKeysFile()
    service = make_create(keys_file)
    await service.execute(count=2, bucket=BUCKET, key=KEY)

    async def fail(api_keys: dict[str, ApiKey]) -> int:
        raise RuntimeError("database is down")

    monkeypatch.setattr(service.users, "replace_load_users", fail)

    with pytest.raises(RuntimeError):
        await service.execute(count=3, bucket=BUCKET, key=KEY)

    assert keys_file.files == {}
    assert await User.objects.filter(is_load_test=True).acount() == 2


@pytest.mark.django_db(transaction=True)
async def test_delete_keeps_real_users() -> None:
    keys_file = FakeKeysFile()
    real = await User.objects.acreate(email="real@example.com")
    await make_create(keys_file).execute(count=2, bucket=BUCKET, key=KEY)

    deleted = await make_delete(keys_file).execute(bucket=BUCKET, key=KEY)

    assert deleted == 2
    assert keys_file.files == {}
    assert [user.pk async for user in User.objects.all()] == [real.pk]
    assert await ApiKey.objects.acount() == 0
