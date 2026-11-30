from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """How fast and how long the mock answers, from the MOCK_ env."""

    model_config = SettingsConfigDict(env_prefix="MOCK_")

    FIRST_TOKEN_SECONDS: float = Field(default=1.0, ge=0)
    TOKENS_PER_SECOND: float = Field(default=50.0, gt=0)
    ANSWER_TOKENS: int = Field(default=200, ge=1)


settings = Settings()
