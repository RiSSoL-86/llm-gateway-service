from constants import (
    BITS_IN_BYTE,
    BITS_IN_MEGABIT,
    NO_VALUE,
    OK_KIND,
    REPORT_COLUMNS,
)
from schemas import RunReport


def render_table(reports: list[RunReport]) -> str:
    """Markdown table of the runs, a row each, and notes under it."""
    lines = [
        _row(cells=REPORT_COLUMNS),
        _row(cells=["---"] * len(REPORT_COLUMNS)),
    ]
    lines += [_row(cells=_cells(report=report)) for report in reports]
    notes = [note for report in reports for note in _notes(report=report)]
    if notes:
        lines += ["", *(f"- {note}" for note in notes)]
    return "\n".join(lines)


def _cells(report: RunReport) -> list[str]:
    run = report.run
    gateway = report.gateway
    error_share = run.errors / run.requests if run.requests else 0
    tokens = gateway.prompt_tokens + gateway.completion_tokens
    seconds = run.duration_seconds
    return [
        run.run_id,
        str(run.clients),
        "yes" if run.stream else "no",
        str(run.duration_seconds),
        str(run.requests),
        f"{run.requests / seconds:.1f}",
        f"{error_share:.1%} ({run.errors})",
        f"{gateway.prompt_tokens} / {gateway.completion_tokens}",
        f"{tokens / seconds:.0f}",
        _ms(report.ttft_p50_ms, report.ttft_p95_ms),
        _ms(report.latency_p50_ms, report.latency_p95_ms),
        _ms(
            gateway.overhead_p50_ms,
            gateway.overhead_p95_ms,
            gateway.overhead_max_ms,
        ),
        _percent(value=report.gateway_cpu_max),
        _megabits(
            report.gateway_network_in_bytes,
            report.gateway_network_out_bytes,
            seconds=seconds,
        ),
        _percent(value=report.mock_cpu_max),
    ]


def _notes(report: RunReport) -> list[str]:
    run = report.run
    notes = []
    if run.workers_finished < run.workers_started:
        notes.append(
            f"{run.run_id}: {run.workers_finished} of {run.workers_started} "
            "workers finished, the numbers are partial"
        )
    errors = {
        kind: count for kind, count in run.kinds.items() if kind != OK_KIND
    }
    if errors:
        notes.append(f"{run.run_id}: client errors: {_counts(counts=errors)}")
    if report.gateway.not_ok:
        notes.append(
            f"{run.run_id}: gateway, not 200 ok: "
            f"{_counts(counts=report.gateway.not_ok)}"
        )
    return notes


def _row(cells: list[str] | tuple[str, ...]) -> str:
    return f"| {' | '.join(cells)} |"


def _ms(*values: float | None) -> str:
    return " / ".join(
        NO_VALUE if value is None else f"{value:.0f}" for value in values
    )


def _percent(value: float | None) -> str:
    return NO_VALUE if value is None else f"{value:.0f}%"


def _megabits(*values: float | None, seconds: int) -> str:
    return " / ".join(
        NO_VALUE
        if value is None
        else f"{value * BITS_IN_BYTE / BITS_IN_MEGABIT / seconds:.1f}"
        for value in values
    )


def _counts(counts: dict[str, int]) -> str:
    ordered = sorted(counts.items(), key=lambda item: -item[1])
    return ", ".join(f"{kind} {count}" for kind, count in ordered)
