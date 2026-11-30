import click
from aws_lambda_powertools import Logger

from config import settings
from constants import DEFAULT_USERS, MAX_USERS
from enums import LoadUsersAction
from exceptions import LoadUsersFailedError
from lgs_common.clients import LgsSsmClient
from schemas import LoadUsersCommand
from services import LoadUsersService

logger = Logger(service="load-users-script", level="WARNING")

ssm_client = LgsSsmClient(logger=logger)

service = LoadUsersService(
    ssm_client=ssm_client,
    instance_parameter=settings.instance_parameter,
    bucket_parameter=settings.KEYS_BUCKET_PARAMETER,
    keys_object=settings.KEYS_OBJECT,
)

CONTEXT_SETTINGS = {"help_option_names": ["-h", "--help"]}


def run(command: LoadUsersCommand) -> None:
    """Run the command on the server and print what it printed."""
    try:
        output = service.execute(command=command)
    except LoadUsersFailedError as error:
        if error.output:
            click.echo(error.output.rstrip(), err=True)
        click.echo(f"Failed: {error}", err=True)
        raise click.exceptions.Exit(code=1) from error

    click.echo(output.rstrip())


@click.group(context_settings=CONTEXT_SETTINGS)
def cli() -> None:
    """Load test users of the gateway: in its database and the keys file."""


@cli.command()
@click.option(
    "--count",
    type=click.IntRange(min=1, max=MAX_USERS),
    default=DEFAULT_USERS,
    show_default=True,
    help="Users to create, each with its own key.",
)
@click.option("--yes", "-y", is_flag=True, help="Run without asking.")
def create(count: int, yes: bool) -> None:
    """Replace the load test users and write their keys file."""
    if not yes:
        click.confirm(
            f"Replace the load test users on server {settings.SERVER} "
            f"with {count} new ones?",
            abort=True,
        )

    run(command=LoadUsersCommand(action=LoadUsersAction.CREATE, count=count))


@cli.command()
@click.option("--yes", "-y", is_flag=True, help="Run without asking.")
def delete(yes: bool) -> None:
    """Delete every load test user and the keys file."""
    if not yes:
        click.confirm(
            f"Delete every load test user on server {settings.SERVER} "
            "and the keys file?",
            abort=True,
        )

    run(command=LoadUsersCommand(action=LoadUsersAction.DELETE))


if __name__ == "__main__":
    cli()
