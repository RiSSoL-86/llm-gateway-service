import aws_cdk as cdk
from aws_cdk import aws_s3 as s3
from aws_cdk import aws_ssm as ssm
from constructs import Construct

from stacks.config import Config


class LoadGeneratorBucketStack(cdk.Stack):
    """Private bucket with the gateway keys of the load test users."""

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

        bucket = s3.Bucket(
            scope=self,
            id="LlmGatewayService-load-generator-keys",
            encryption=s3.BucketEncryption.S3_MANAGED,
            enforce_ssl=True,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            removal_policy=cdk.RemovalPolicy.DESTROY,
            auto_delete_objects=True,
        )

        ssm.StringParameter(
            scope=self,
            id="LlmGatewayService-load-generator-keys-name",
            parameter_name=f"{config.load_generator_prefix}/keys/name",
            string_value=bucket.bucket_name,
        )
