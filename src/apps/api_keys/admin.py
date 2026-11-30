from typing import TYPE_CHECKING, Any, final, override

from django.contrib import admin

from apps.api_keys.models import ApiKey

if TYPE_CHECKING:
    from django.http import HttpRequest


@final
@admin.register(ApiKey)
class ApiKeyAdmin(admin.ModelAdmin):  # type: ignore[type-arg]
    """Show gateway keys; deleting one revokes it at once."""

    list_display = ("prefix", "user", "created_at")
    list_display_links = list_display
    list_select_related = ("user",)
    search_fields = ("user__email", "prefix")
    ordering = ("-created_at",)
    readonly_fields = ("user", "prefix", "key_hash", "created_at")

    @override
    def has_add_permission(self, request: HttpRequest) -> bool:
        """Keys are issued by the API only: the admin never sees one."""
        return False

    @override
    def has_change_permission(
        self, request: HttpRequest, obj: Any = None
    ) -> bool:
        """A key is never edited, only revoked."""
        return False
