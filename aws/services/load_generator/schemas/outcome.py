from dataclasses import dataclass
from http import HTTPStatus


@dataclass(frozen=True, slots=True)
class Outcome:
    """Result of one request: status None when no answer came."""

    status: int | None
    latency_ms: float
    ttft_ms: float | None = None
    error: str | None = None

    @property
    def ok(self) -> bool:
        """Tell if the gateway answered 200 in full."""
        return self.status == HTTPStatus.OK and self.error is None

    @property
    def kind(self) -> str:
        """The status code, or the error that spoiled the answer."""
        return self.error or str(self.status)
