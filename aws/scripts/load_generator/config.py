from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Where the load test lives in AWS, from the Makefile env."""

    AWS_DEFAULT_REGION: str

    LAMBDA_FUNCTION_NAME: str = "llm-gateway-service-load-generator"
    LAMBDA_LOG_GROUP: str = "/llm-gateway-service/lambdas/load-generator"
    METRICS_NAMESPACE: str = "LlmGatewayService/LoadGenerator"
    GATEWAY_LOG_GROUP: str = "/llm-gateway-service/servers"
    SERVERS_PATH: str = "/llm-gateway-service/servers"
    MOCK_PATH: str = "/llm-gateway-service/mock-open-router"


settings = Settings()
