from typing import TYPE_CHECKING, Final, final

import boto3
from aws_lambda_powertools import Logger
from botocore.exceptions import BotoCoreError, ClientError

from lgs_common.clients.base import BaseClient
from lgs_common.schemas import ShellInvocation

if TYPE_CHECKING:
    from mypy_boto3_ssm import SSMClient

SHELL_DOCUMENT: Final = "AWS-RunShellScript"


@final
class LgsSsmClient(BaseClient):
    """Reads parameters and runs shell commands on instances."""

    def __init__(self, logger: Logger) -> None:
        super().__init__(logger=logger)
        self._client: SSMClient = boto3.client("ssm")

    def get_parameter(self, name: str) -> str:
        """Read one plain parameter."""
        try:
            response = self._client.get_parameter(Name=name)
        except BotoCoreError, ClientError:
            self._logger.exception("SSM parameter read failed", parameter=name)
            raise

        return response["Parameter"]["Value"]

    def get_parameters_by_path(self, path: str) -> dict[str, str]:
        """Every parameter under the path, by its full name."""
        parameters: dict[str, str] = {}
        paginator = self._client.get_paginator("get_parameters_by_path")
        try:
            for page in paginator.paginate(Path=path, Recursive=True):
                parameters.update(
                    {
                        parameter["Name"]: parameter["Value"]
                        for parameter in page["Parameters"]
                    }
                )
        except BotoCoreError, ClientError:
            self._logger.exception("SSM parameters read failed", path=path)
            raise

        return parameters

    def send_shell(
        self, instance_id: str, commands: list[str], timeout_seconds: int
    ) -> str:
        """Start the commands on the instance, return the command id."""
        try:
            response = self._client.send_command(
                InstanceIds=[instance_id],
                DocumentName=SHELL_DOCUMENT,
                Parameters={
                    "commands": commands,
                    "executionTimeout": [str(timeout_seconds)],
                },
            )
        except BotoCoreError, ClientError:
            self._logger.exception(
                "SSM command failed to start", instance_id=instance_id
            )
            raise

        command_id = response["Command"]["CommandId"]
        self._logger.info(
            "SSM command sent", instance_id=instance_id, command_id=command_id
        )

        return command_id

    def get_invocation(
        self, command_id: str, instance_id: str
    ) -> ShellInvocation | None:
        """State of the command on the instance, None until SSM knows it."""
        try:
            response = self._client.get_command_invocation(
                CommandId=command_id, InstanceId=instance_id
            )
        except self._client.exceptions.InvocationDoesNotExist:
            return None
        except BotoCoreError, ClientError:
            self._logger.exception(
                "SSM command state read failed",
                instance_id=instance_id,
                command_id=command_id,
            )
            raise

        return ShellInvocation(
            status=response["Status"],
            stdout=response["StandardOutputContent"],
            stderr=response["StandardErrorContent"],
        )
