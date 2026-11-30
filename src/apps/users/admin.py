from typing import TYPE_CHECKING, final

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import Group
from django.utils.translation import gettext_lazy as _

from apps.users.models import User

if TYPE_CHECKING:
    from django.db.models import QuerySet
    from django.http import HttpRequest


@final
class UserAdmin(DjangoUserAdmin):  # type: ignore[type-arg]
    """Configure user administration."""

    list_display = ("id", "email", "is_active", "is_staff", "date_joined")
    list_display_links = list_display
    list_filter = ("is_active", "is_staff", "is_load_test")
    readonly_fields = ("is_load_test",)
    actions = ("block", "unblock")
    ordering = ("email",)
    filter_horizontal = ()
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            _("Personal info"),
            {"fields": ("first_name", "last_name")},
        ),
        (
            _("Permissions"),
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "is_load_test",
                )
            },
        ),
        (_("Important dates"), {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2"),
            },
        ),
    )
    search_fields = ("first_name", "last_name", "email")

    @admin.action(description=_("Block: the key stops working at once"))
    def block(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        """Block the users; saved one by one so their keys leave the cache."""
        for user in queryset.filter(is_active=True):
            user.is_active = False
            user.save(update_fields=["is_active"])

    @admin.action(description=_("Unblock"))
    def unblock(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        """Let the users and their keys in again."""
        queryset.update(is_active=True)


admin.site.register(User, UserAdmin)
admin.site.unregister(Group)
