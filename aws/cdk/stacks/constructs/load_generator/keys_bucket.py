from aws_cdk import aws_ssm as ssm
from constructs import Construct

from stacks.config import Config


class LoadGeneratorKeysBucketConstruct(Construct):
    """Values LoadGeneratorBucketStack publishes, for other stacks to read."""

    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        config: Config,
    ) -> None:
        super().__init__(scope=scope, id=construct_id)

        self.name = ssm.StringParameter.value_for_string_parameter(
            scope=self,
            parameter_name=f"{config.load_generator_prefix}/keys/name",
        )
