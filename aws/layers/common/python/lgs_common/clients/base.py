from aws_lambda_powertools import Logger


class BaseClient:
    """Base for every client that logs its calls."""

    def __init__(self, logger: Logger) -> None:
        self._logger = logger
