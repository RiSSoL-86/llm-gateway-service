from datetime import datetime, timedelta
from typing import Any

import click
from aws_lambda_powertools import Logger
from botocore.exceptions import BotoCoreError, ClientError
from pydantic import ValidationError

from config import settings
from exceptions import RunNotFoundError, StartFailedError
from lgs_common.clients import (
    LgsCloudWatchClient,
    LgsLambdaClient,
    LgsLogsClient,
    LgsSsmClient,
)
from lgs_common.constants import RAMP_SECONDS
from lgs_common.exceptions import QueryFailedError
from parsers import parse_run_start
from schemas import LoadTest, RunReport
from services import LoadReportService, LoadStarterService
from utils import render_table

logger = Logger(service="load-generator-start-script", level="WARNING")

lambda_client = LgsLambdaClient(logger=logger)

starter = LoadStarterService(
    lambda_client=lambda_client, function_name=settings.LAMBDA_FUNCTION_NAME
)
reporter = LoadReportService(
    logs_client=LgsLogsClient(logger=logger),
    cloudwatch_client=LgsCloudWatchClient(logger=logger),
    ssm_client=LgsSsmClient(logger=logger),
    lambda_log_group=settings.LAMBDA_LOG_GROUP,
    gateway_log_group=settings.GATEWAY_LOG_GROUP,
    metrics_namespace=settings.METRICS_NAMESPACE,
    servers_path=settings.SERVERS_PATH,
    mock_path=settings.MOCK_PATH,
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
@click.option(
    "--ramp",
    type=int,
    help=(
        f"Seconds over which the clients join, 0 for all at once. "
        f"Default {RAMP_SECONDS}, half of a shorter load."
    ),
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
    ramp: int | None,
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
            **({} if ramp is None else {"ramp_seconds": ramp}),
        )
    except ValidationError as error:
        raise click.UsageError(message=str(error)) from error

    if not yes:
        click.confirm(
            f"Send {load.workers * load.concurrency} clients "
            f"({load.workers} workers x {load.concurrency}) at the gateway "
            f"for {load.duration_seconds}s, joining over "
            f"{load.ramp_seconds}s?",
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
    click.echo(f"Report, after the run: make report run={run.run_id}")


def check_run_ids(
    ctx: click.Context, param: click.Parameter, value: tuple[str, ...]
) -> tuple[str, ...]:
    """Refuse anything that is not a run id before AWS is asked."""
    for run_id in value:
        try:
            parse_run_start(run_id=run_id)
        except ValueError as error:
            raise click.BadParameter(message=str(error)) from error
    return value


@cli.command()
@click.argument("run_ids", nargs=-1, required=True, callback=check_run_ids)
def report(run_ids: tuple[str, ...]) -> None:
    """Print a table of the runs: load, answer times, errors, CPU."""
    reports: list[RunReport] = []
    for run_id in run_ids:
        click.echo(f"Reading run {run_id}...", err=True)
        try:
            reports.append(reporter.execute(run_id=run_id))
        except RunNotFoundError as error:
            click.echo(f"Skipped: {error}", err=True)
        except (BotoCoreError, ClientError, QueryFailedError) as error:
            click.echo(f"Report failed: {error}", err=True)
            raise click.exceptions.Exit(code=1) from error

    if not reports:
        raise click.exceptions.Exit(code=1)
    click.echo(render_table(reports=reports))


if __name__ == "__main__":
    cli()
