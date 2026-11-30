from typing import final, override

from django.apps import AppConfig


@final
class ApiKeysConfig(AppConfig):
    """Configure the gateway keys application."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.api_keys"
    verbose_name = "API keys"

    @override
    def ready(self) -> None:
        """Connect the signals that drop revoked keys from the cache."""
        from apps.api_keys import signals  # noqa: F401
