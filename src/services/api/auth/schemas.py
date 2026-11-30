from typing import final

from pydantic import BaseModel, EmailStr, Field

from services.registration.login_code.constants import CODE_DIGITS


@final
class KeyCodeRequest(BaseModel):
    """Ask for a one-time code to the email."""

    email: EmailStr = Field(description="The code is sent here")


@final
class KeyCodeData(BaseModel):
    """Tell how long the sent code works."""

    expires_in: int = Field(description="Seconds the code works")


@final
class KeyCodeResponse(BaseModel):
    """Wrap the answer in `data`, like OpenRouter does."""

    data: KeyCodeData


@final
class KeyRequest(BaseModel):
    """Trade the email and its code for the gateway key."""

    email: EmailStr
    code: str = Field(
        pattern=rf"^\d{{{CODE_DIGITS}}}$",
        description=f"{CODE_DIGITS} digits from the email",
    )


@final
class KeyResponse(BaseModel):
    """Give the key the same way as OpenRouter `POST /auth/keys`."""

    key: str = Field(description="Shown once: only its hash is kept")
    user_id: str
