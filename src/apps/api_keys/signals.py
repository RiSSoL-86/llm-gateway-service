from functools import partial
from typing import Any

from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from apps.api_keys.cache import KeyCache
from apps.api_keys.models import ApiKey
from apps.users.models import User


@receiver(signal=post_delete, sender=ApiKey)
def forget_deleted_key(instance: ApiKey, **kwargs: Any) -> None:
    """Drop a revoked or replaced key from the cache once it is committed."""
    transaction.on_commit(
        func=partial(KeyCache.forget, key_hashes=[instance.key_hash])
    )


@receiver(signal=post_save, sender=User)
def forget_blocked_user_key(instance: User, **kwargs: Any) -> None:
    """Drop the key of a blocked user from the cache once it is committed."""
    if instance.is_active:
        return
    key_hashes = list(
        ApiKey.objects.filter(user=instance).values_list("key_hash", flat=True)
    )
    transaction.on_commit(func=partial(KeyCache.forget, key_hashes=key_hashes))
