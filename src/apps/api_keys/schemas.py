from typing import final

from pydantic import BaseModel


@final
class KeyUser(BaseModel):
    """Who a gateway key belongs to, as the proxy needs it."""

    user_id: str
    is_load_test: bool = False
