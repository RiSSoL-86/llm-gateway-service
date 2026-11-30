from typing import final


@final
class LoadUsersFailedError(Exception):
    """The server command did not finish with success."""

    def __init__(self, reason: str, output: str = "") -> None:
        super().__init__(reason)
        self.output = output
