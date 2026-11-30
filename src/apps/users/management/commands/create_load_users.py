import asyncio
from typing import TYPE_CHECKING, Any, final, override

from django.core.management.base import BaseCommand, CommandError

from services.load_users.constants import MAX_LOAD_USERS
from services.load_users.services.create import CreateLoadUsersService

if TYPE_CHECKING:
    from argparse import ArgumentParser


@final
class Command(BaseCommand):
    """Make the load test users, their open keys go to S3 only."""

    help = "Replace the load test users and write their keys to S3."

    @override
    def add_arguments(self, parser: ArgumentParser) -> None:
        """Take how many users and where their keys go."""
        parser.add_argument("--count", type=int, required=True)
        parser.add_argument("--bucket", required=True)
        parser.add_argument("--key", required=True)

    @override
    def handle(self, *args: Any, **options: Any) -> None:
        """Create the users and print only how many."""
        count: int = options["count"]
        if not 1 <= count <= MAX_LOAD_USERS:
            raise CommandError(f"--count must be from 1 to {MAX_LOAD_USERS}")
        created = asyncio.run(
            CreateLoadUsersService().execute(
                count=count, bucket=options["bucket"], key=options["key"]
            )
        )
        self.stdout.write(
            f"Created {created} load test users, "
            f"keys in s3://{options['bucket']}/{options['key']}"
        )
