import json
from typing import Any

import httpx

from lgs_common.schemas import WorkerEvent
from schemas import Outcome, Stats

GATEWAY_URL = "https://gateway.test/api/v1"
KEYS_BUCKET = "test-load-generator-keys"
KEYS_OBJECT = "keys.txt"
SECRET_KEYS = ("sk-test-1", "sk-test-2", "sk-test-3")
ANSWER = {"choices": [{"message": {"role": "assistant", "content": "Hi"}}]}
CHUNK = 'data: {"choices":[{"delta":{"content":"Hi"}}]}\n\n'
STREAM = f"{CHUNK}data: [DONE]\n\n"
STREAM_CUT = CHUNK
STATS = Stats(
    requests=10,
    errors=2,
    kinds={"200": 8, "429": 2},
    latency_p50_ms=120,
    latency_p95_ms=300,
    latency_max_ms=450,
    ttft_p50_ms=None,
    ttft_p95_ms=None,
)


class FakeS3:
    """S3 holding one object."""

    def __init__(self, content: bytes) -> None:
        self.content = content
        self.read: list[tuple[str, str]] = []

    def get_object(self, bucket: str, key: str) -> bytes:
        """Answer with the content, keeping what was asked."""
        self.read.append((bucket, key))
        return self.content


class FakeReporter:
    """Reporter that keeps every window it is given."""

    def __init__(self) -> None:
        self.windows: list[list[Outcome]] = []

    def execute(self, outcomes: list[Outcome]) -> None:
        """Keep the window."""
        self.windows.append(outcomes)


class FakeShooter:
    """Shooter that keeps the load it is given and answers with STATS."""

    def __init__(self) -> None:
        self.shot: list[tuple[WorkerEvent, list[str]]] = []

    def execute(self, event: WorkerEvent, keys: list[str]) -> Stats:
        """Keep the load."""
        self.shot.append((event, keys))
        return STATS


class Gateway:
    """Gateway answering every request the same way, keeping the asks."""

    def __init__(self, status: int = 200, content: str | None = None) -> None:
        self.status = status
        self.content = json.dumps(ANSWER) if content is None else content
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        return httpx.Response(status_code=self.status, text=self.content)

    @property
    def bodies(self) -> list[dict[str, Any]]:
        """The JSON bodies sent."""
        return [json.loads(request.content) for request in self.requests]


class Context:
    """The parts of the Lambda context Powertools puts in every log line."""

    function_name = "test-load-generator"
    memory_limit_in_mb = 1024
    invoked_function_arn = (
        "arn:aws:lambda:test-region-1:000000000000:function:"
        "test-load-generator"
    )
    aws_request_id = "5d4c3b2a"

    @staticmethod
    def get_remaining_time_in_millis() -> int:
        return 900_000
