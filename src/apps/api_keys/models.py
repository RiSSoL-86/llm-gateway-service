from typing import final, override

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


@final
class ApiKey(models.Model):
    """Keep the hash of the one gateway key of a user."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="api_key",
        verbose_name=_("user"),
    )
    key_hash = models.CharField(_("key hash"), max_length=64, unique=True)
    prefix = models.CharField(_("key start"), max_length=16)
    created_at = models.DateTimeField(_("created at"), auto_now_add=True)

    class Meta:
        """Name the keys in the admin."""

        verbose_name = _("API key")
        verbose_name_plural = _("API keys")

    @override
    def __str__(self) -> str:
        """Show the start of the key, the rest is never stored."""
        return f"{self.prefix}..."
