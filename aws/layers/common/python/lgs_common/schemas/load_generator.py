from pydantic import BaseModel, Field

from lgs_common.constants import MAX_CLIENTS, MAX_LOAD_SECONDS


class LoadShape(BaseModel):
    """What every client of a worker sends and for how long."""

    concurrency: int = Field(default=50, ge=1, le=MAX_CLIENTS)
    duration_seconds: int = Field(default=300, ge=10, le=MAX_LOAD_SECONDS)
    stream: bool = False
    model: str = "openai/gpt-4o-mini"
    max_tokens: int = Field(default=200, ge=1, le=4000)
    pause_seconds: float = Field(default=0, ge=0, le=60)


class WorkerEvent(LoadShape):
    """Share of the load test one worker runs."""

    run_id: str
    worker_index: int = Field(ge=0)
