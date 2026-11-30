from enum import StrEnum


class LoadUsersAction(StrEnum):
    """Django management command run in the gateway container."""

    CREATE = "create_load_users"
    DELETE = "delete_load_users"
