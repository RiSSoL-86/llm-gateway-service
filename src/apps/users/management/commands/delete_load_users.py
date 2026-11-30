import asyncio
from typing import TYPE_CHECKING, Any, final, override

from django.core.management.base import BaseCommand

from services.load_users.services.delete import DeleteLoadUsersService

if TYPE_CHECKING:
    from argparse import ArgumentParser


@final
class Command(BaseCommand):
    """Remove the load test users and their keys file."""

    help = "Delete the load test users and their keys file in S3."

    @override
    def add_arguments(self, parser: ArgumentParser) -> None:
        """Take where the keys file is."""
        parser.add_argument("--bucket", required=True)
        parser.add_argument("--key", required=True)

    @override
    def handle(self, *args: Any, **options: Any) -> None:
        """Delete the users and print how many."""
        deleted = asyncio.run(
            DeleteLoadUsersService().execute(
                bucket=options["bucket"], key=options["key"]
            )
        )
        self.stdout.write(f"Deleted {deleted} load test users")
