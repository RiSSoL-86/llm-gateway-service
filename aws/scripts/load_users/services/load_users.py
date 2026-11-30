import shlex
import time
from typing import final, override

from botocore.exceptions import BotoCoreError, ClientError

from constants import (
    COMMAND_TIMEOUT_SECONDS,
    GATEWAY_SERVICE,
    POLL_SECONDS,
    RUNNING_STATUSES,
    SUCCESS,
    WAIT_SECONDS,
)
from exceptions import LoadUsersFailedError
from lgs_common.clients import LgsSsmClient
from lgs_common.schemas import ShellInvocation
from lgs_common.services import BaseService
from schemas import LoadUsersCommand


@final
class LoadUsersService(BaseService):
    """Runs a load users command of Django in the gateway container."""

    def __init__(
        self,
        ssm_client: LgsSsmClient,
        instance_parameter: str,
        bucket_parameter: str,
        keys_object: str,
        poll_seconds: float = POLL_SECONDS,
        wait_seconds: float = WAIT_SECONDS,
    ) -> None:
        self._ssm_client = ssm_client
        self._instance_parameter = instance_parameter
        self._bucket_parameter = bucket_parameter
        self._keys_object = keys_object
        self._poll_seconds = poll_seconds
        self._wait_seconds = wait_seconds

    @override
    def execute(self, command: LoadUsersCommand) -> str:
        """Run the command on the server over SSM, return what it printed."""
        try:
            instance_id = self._ssm_client.get_parameter(
                name=self._instance_parameter
            )
            bucket = self._ssm_client.get_parameter(
                name=self._bucket_parameter
            )
            command_id = self._ssm_client.send_shell(
                instance_id=instance_id,
                commands=self._shell(command=command, bucket=bucket),
                timeout_seconds=COMMAND_TIMEOUT_SECONDS,
            )
            invocation = self._wait(
                command_id=command_id, instance_id=instance_id
            )
        except (BotoCoreError, ClientError) as error:
            raise LoadUsersFailedError(reason=str(error)) from error

        if invocation.status != SUCCESS:
            raise LoadUsersFailedError(
                reason=f"server command {invocation.status}",
                output=invocation.stdout + invocation.stderr,
            )

        return invocation.stdout

    def _shell(self, command: LoadUsersCommand, bucket: str) -> list[str]:
        """Find the gateway container and run manage.py in it."""
        manage = shlex.join(
            command.manage_args(bucket=bucket, key=self._keys_object)
        )
        return [
            "set -e",
            "container=$(docker ps -q --filter "
            f"label=com.docker.compose.service={GATEWAY_SERVICE} "
            "| head -n 1)",
            'test -n "$container" || '
            '{ echo "Gateway container is not running" >&2; exit 1; }',
            f'docker exec "$container" {manage}',
        ]

    def _wait(self, command_id: str, instance_id: str) -> ShellInvocation:
        """Poll the command until it ends or the wait runs out."""
        deadline = time.monotonic() + self._wait_seconds
        while True:
            invocation = self._ssm_client.get_invocation(
                command_id=command_id, instance_id=instance_id
            )
            if invocation and invocation.status not in RUNNING_STATUSES:
                return invocation
            if time.monotonic() >= deadline:
                raise LoadUsersFailedError(
                    reason=f"no answer from the server, command {command_id}"
                )
            time.sleep(self._poll_seconds)
