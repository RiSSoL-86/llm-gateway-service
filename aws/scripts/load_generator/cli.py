from datetime import datetime, timedelta
from typing import Any

import click
from aws_lambda_powertools import Logger
from pydantic import ValidationError

from config import settings
from exceptions import StartFailedError
from lgs_common.clients import LgsLambdaClient
from schemas import LoadTest
from services import LoadStarterService

logger = Logger(service="load-generator-start-script", level="WARNING")

lambda_client = LgsLambdaClient(logger=logger)

starter = LoadStarterService(
    lambda_client=lambda_client, function_name=settings.LAMBDA_FUNCTION_NAME
)

CONTEXT_SETTINGS = {"help_option_names": ["-h", "--help"]}


def default(field: str) -> Any:
    """The default the load test takes for the field."""
    return LoadTest.model_fields[field].default


@click.group(context_settings=CONTEXT_SETTINGS)
def cli() -> None:
    """Load tests of the gateway: the load itself runs in Lambda."""


@cli.command()
@click.option(
    "--workers",
    type=int,
    default=default(field="workers"),
    show_default=True,
    help="Copies of the load generator Lambda running at once.",
)
@click.option(
    "--concurrency",
    type=int,
    default=default(field="concurrency"),
    show_default=True,
    help="Clients in every copy, each with its own test user key.",
)
@click.option(
    "--duration",
    type=int,
    default=default(field="duration_seconds"),
    show_default=True,
    help="Seconds the clients keep sending.",
)
@click.option(
    "--stream",
    type=bool,
    default=default(field="stream"),
    show_default=True,
    help="Ask for streamed answers.",
)
@click.option("--model", default=default(field="model"), show_default=True)
@click.option(
    "--max-tokens",
    type=int,
    default=default(field="max_tokens"),
    show_default=True,
)
@click.option(
    "--pause",
    type=float,
    default=default(field="pause_seconds"),
    show_default=True,
    help="Seconds a client waits after every answer.",
)
@click.option("--yes", "-y", is_flag=True, help="Start without asking.")
def start(
    workers: int,
    concurrency: int,
    duration: int,
    stream: bool,
    model: str,
    max_tokens: int,
    pause: float,
    yes: bool,
) -> None:
    """Start the Lambda copies of a load test and print its run id."""
    try:
        load = LoadTest(
            workers=workers,
            concurrency=concurrency,
            duration_seconds=duration,
            stream=stream,
            model=model,
            max_tokens=max_tokens,
            pause_seconds=pause,
        )
    except ValidationError as error:
        raise click.UsageError(message=str(error)) from error

    if not yes:
        click.confirm(
            f"Send {load.workers * load.concurrency} clients "
            f"({load.workers} workers x {load.concurrency}) at the gateway "
            f"for {load.duration_seconds}s?",
            abort=True,
        )

    try:
        run = starter.execute(load=load)
    except StartFailedError as error:
        click.echo(f"Start failed: {error.__cause__}", err=True)
        if error.started:
            click.echo(
                f"Already running: {error.started} workers of run "
                f"{error.run_id}",
                err=True,
            )
        raise click.exceptions.Exit(code=1) from error

    ends = datetime.now().astimezone() + timedelta(
        seconds=load.duration_seconds
    )
    click.echo(
        f"Started run {run.run_id}: {run.workers} workers, "
        f"{run.clients} clients, until about {ends:%H:%M:%S}"
    )
    click.echo(
        f"Metrics: CloudWatch, namespace {settings.METRICS_NAMESPACE}, "
        f"Run = {run.run_id}, service = load-generator"
    )
    click.echo("Logs: make logs")


if __name__ == "__main__":
    cli()
