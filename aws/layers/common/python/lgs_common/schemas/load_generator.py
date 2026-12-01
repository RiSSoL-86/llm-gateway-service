from typing import Self

from pydantic import BaseModel, Field, model_validator

from lgs_common.constants import MAX_CLIENTS, MAX_LOAD_SECONDS, RAMP_SECONDS


class LoadShape(BaseModel):
    """What every client of a worker sends and for how long."""

    concurrency: int = Field(default=50, ge=1, le=MAX_CLIENTS)
    duration_seconds: int = Field(default=300, ge=10, le=MAX_LOAD_SECONDS)
    stream: bool = False
    model: str = "openai/gpt-4o-mini"
    max_tokens: int = Field(default=200, ge=1, le=4000)
    pause_seconds: float = Field(default=0, ge=0, le=60)
    # Clients join evenly over these first seconds, not all at once
    ramp_seconds: int = Field(default=RAMP_SECONDS, ge=0, le=MAX_LOAD_SECONDS)

    @model_validator(mode="after")
    def _ramp_inside_duration(self) -> Self:
        if "ramp_seconds" not in self.model_fields_set:
            # A short load joins over its first half by default
            self.ramp_seconds = min(RAMP_SECONDS, self.duration_seconds // 2)
        elif self.ramp_seconds >= self.duration_seconds:
            raise ValueError("ramp_seconds must be less than duration_seconds")
        return self


class WorkerEvent(LoadShape):
    """Share of the load test one worker runs."""

    run_id: str
    worker_index: int = Field(ge=0)
