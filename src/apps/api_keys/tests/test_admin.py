import pytest
from django.contrib.admin.sites import site
from django.test import RequestFactory

from apps.api_keys.constants import CACHE_KEY
from apps.api_keys.models import ApiKey
from apps.common.redis import RedisClient
from apps.users.models import User

pytestmark = pytest.mark.django_db(transaction=True)


def make_user(email: str) -> User:
    user = User.objects.create(email=email)
    ApiKey.objects.create(
        user=user, key_hash=email.ljust(64, "0"), prefix="sk-gw-x"
    )
    return user


def cache_key(user: User) -> str:
    return CACHE_KEY.format(key_hash=user.api_key.key_hash)


def test_block_action_forgets_keys(redis) -> None:
    blocked = make_user(email="a@example.com")
    kept = make_user(email="b@example.com")
    client = RedisClient.get_sync()
    for user in (blocked, kept):
        client.set(name=cache_key(user=user), value=str(user.pk))
    admin = site.get_model_admin(User)

    admin.block(
        request=RequestFactory().post("/"),
        queryset=User.objects.filter(pk=blocked.pk),
    )

    blocked.refresh_from_db()
    assert not blocked.is_active
    assert client.get(name=cache_key(user=blocked)) is None
    assert client.get(name=cache_key(user=kept)) == str(kept.pk)


def test_deleting_key_in_admin_forgets_it(redis) -> None:
    user = make_user(email="a@example.com")
    client = RedisClient.get_sync()
    client.set(name=cache_key(user=user), value=str(user.pk))
    key_admin = site.get_model_admin(ApiKey)

    key_admin.delete_queryset(
        request=RequestFactory().post("/"), queryset=ApiKey.objects.all()
    )

    assert not ApiKey.objects.exists()
    assert client.get(name=cache_key(user=user)) is None


def test_admin_cannot_add_or_edit_keys() -> None:
    key_admin = site.get_model_admin(ApiKey)
    request = RequestFactory().get("/")

    assert not key_admin.has_add_permission(request=request)
    assert not key_admin.has_change_permission(request=request)
