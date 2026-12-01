from typing import final


@final
class StartFailedError(Exception):
    """Lambda refused a copy, the ones before it already run."""

    def __init__(self, run_id: str, started: int) -> None:
        super().__init__(f"run {run_id}: {started} workers already started")
        self.run_id = run_id
        self.started = started


@final
class RunNotFoundError(Exception):
    """No copy of the run has logged anything."""

    def __init__(self, run_id: str) -> None:
        super().__init__(f"run {run_id}: no load generator logs")
        self.run_id = run_id
