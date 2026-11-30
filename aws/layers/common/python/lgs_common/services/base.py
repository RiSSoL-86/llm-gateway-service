from abc import ABC, abstractmethod
from typing import Any

from aws_lambda_powertools import Logger


class BaseService(ABC):
    """Base for every service: execute is the one operation it is built for."""

    @abstractmethod
    def execute(self, *args: Any, **kwargs: Any) -> Any:
        """Run the business operation."""
        raise NotImplementedError


class BaseObservedService(BaseService):
    """Base for every service that logs: the logger comes first and is kept."""

    def __init__(self, logger: Logger) -> None:
        self._logger = logger
