from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Where the load generator Lambda is, from the Makefile env."""

    AWS_DEFAULT_REGION: str

    LAMBDA_FUNCTION_NAME: str = "llm-gateway-service-load-generator"
    METRICS_NAMESPACE: str = "LlmGatewayService/LoadGenerator"


settings = Settings()
