from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Everything CDK puts into the Lambda environment, checked on import."""

    GATEWAY_URL: str
    KEYS_BUCKET: str
    KEYS_OBJECT: str

    LOG_LEVEL: str = "INFO"
    METRICS_NAMESPACE: str = "LlmGatewayService/LoadGenerator"


settings = Settings()
