import aws_cdk as cdk
from aws_cdk import aws_lambda as lambda_
from aws_cdk import aws_logs as logs
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_ssm as ssm
from constructs import Construct

from stacks.config import Config
from stacks.constructs.layers import LayersConstruct
from stacks.constructs.load_generator.keys_bucket import (
    LoadGeneratorKeysBucketConstruct,
)


class LoadGeneratorLambdaStack(cdk.Stack):
    """Lambda that sends its share of the load to the gateway."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: Config,
        description: str,
    ) -> None:
        super().__init__(
            scope=scope,
            id=construct_id,
            description=description,
        )

        # Keys bucket
        keys = LoadGeneratorKeysBucketConstruct(
            scope=self,
            construct_id="KeysBucket",
            config=config,
        )

        # Layers
        layers = LayersConstruct(
            scope=self,
            construct_id="Layers",
            config=config,
        )

        bucket = s3.Bucket.from_bucket_name(
            scope=self,
            id="LlmGatewayService-load-generator-keys",
            bucket_name=keys.name,
        )
        gateway_host = ssm.StringParameter.value_for_string_parameter(
            scope=self,
            parameter_name=f"{config.servers_prefix}/1/host",
        )

        # Load generator logs
        log_group = logs.LogGroup(
            scope=self,
            id="LlmGatewayService-load-generator-logs",
            log_group_name=(f"{config.lambdas_logs_prefix}/load-generator"),
            retention=config.log_retention,
            removal_policy=cdk.RemovalPolicy.DESTROY,
        )

        # Load generator Lambda
        load_generator = lambda_.Function(
            scope=self,
            id="LlmGatewayService-load-generator",
            function_name=f"{config.resource_prefix}-load-generator",
            description="Sends chat completions to the gateway under load",
            runtime=lambda_.Runtime.PYTHON_3_14,
            architecture=lambda_.Architecture.X86_64,
            code=lambda_.Code.from_asset(
                path="../services/load_generator",
                exclude=[
                    ".venv",
                    "__pycache__",
                    "*.pyc",
                    "*.egg-info",
                    ".ruff_cache",
                    ".mypy_cache",
                    ".pytest_cache",
                    "tests",
                ],
            ),
            handler="handler.handler",
            layers=[layers.common],
            environment={
                "GATEWAY_URL": f"https://{gateway_host}/api/v1",
                "KEYS_BUCKET": keys.name,
                "KEYS_OBJECT": config.load_generator_keys_object,
                "METRICS_NAMESPACE": config.load_generator_namespace,
                "POWERTOOLS_SERVICE_NAME": "load-generator",
                "LOG_LEVEL": "INFO",
            },
            log_group=log_group,
            timeout=cdk.Duration.minutes(amount=15),
            memory_size=1769,
            retry_attempts=0,
            max_event_age=cdk.Duration.minutes(amount=2),
        )

        bucket.grant_read(
            identity=load_generator,
            objects_key_pattern=config.load_generator_keys_object,
        )
