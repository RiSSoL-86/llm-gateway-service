from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Where the gateway server and the keys bucket are, from the env."""

    AWS_DEFAULT_REGION: str

    SERVER: int = 1
    SERVERS_PREFIX: str = "/llm-gateway-service/servers"
    KEYS_BUCKET_PARAMETER: str = (
        "/llm-gateway-service/load-generator/keys/name"
    )
    KEYS_OBJECT: str = "keys.txt"

    @property
    def instance_parameter(self) -> str:
        """SSM parameter with the instance id of the server."""
        return f"{self.SERVERS_PREFIX}/{self.SERVER}/instance-id"


settings = Settings()
