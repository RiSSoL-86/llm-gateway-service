from pydantic import BaseModel, Field

from constants import MAX_WORKERS
from lgs_common.schemas import LoadShape


class LoadTest(LoadShape):
    """Load test the operator asks for: the shape times the copies."""

    workers: int = Field(default=1, ge=1, le=MAX_WORKERS)


class LoadRun(BaseModel):
    """Load test the Lambda copies were started for."""

    run_id: str
    workers: int
    clients: int
