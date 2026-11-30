from pydantic import BaseModel


class ErrorDetail(BaseModel):
    """What went wrong, OpenRouter style."""

    code: int
    message: str


class ErrorResponse(BaseModel):
    """An OpenRouter error answer."""

    error: ErrorDetail
