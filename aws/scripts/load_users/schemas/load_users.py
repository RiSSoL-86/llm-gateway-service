from pydantic import BaseModel, Field

from constants import MAX_USERS
from enums import LoadUsersAction


class LoadUsersCommand(BaseModel):
    """What to do with the load test users; count only for create."""

    action: LoadUsersAction
    count: int | None = Field(default=None, ge=1, le=MAX_USERS)

    def manage_args(self, bucket: str, key: str) -> list[str]:
        """Arguments of manage.py for the command."""
        args = [
            "python",
            "manage.py",
            self.action.value,
            "--bucket",
            bucket,
            "--key",
            key,
        ]
        if self.count is not None:
            args += ["--count", str(self.count)]

        return args
