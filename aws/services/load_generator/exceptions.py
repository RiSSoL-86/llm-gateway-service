from typing import final


@final
class NoKeysError(Exception):
    """The keys object holds no gateway key to send the load with."""
