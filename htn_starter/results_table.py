"""Results tables for running many scenarios at once."""
from dataclasses import dataclass

from .planner import Status


@dataclass(frozen=True)
class ResultRow:
    name: str
    expected: str
    outcome: str
    actions: str
    expansions: int
    backtracks: int
    verdict: str


def make_result_row(report) -> ResultRow:
    """Summarise a runner.RunReport as one table row."""
    outcome = report.outcome
    if outcome is None:
        status, expansions, backtracks = "error", 0, 0
    else:
        status = {Status.SUCCESS: "plan found", Status.FAILURE: "no plan (None)",
                  Status.LIMIT_REACHED: "search limit"}[outcome.status]
        expansions, backtracks = outcome.stats.expansions, outcome.stats.backtracks
    if report.plan is None:
        actions = "-"
    else:
        actions = str(len(report.plan))
    return ResultRow(
        name=report.scenario.name,
        expected="solvable" if report.scenario.expected_solvable else "impossible",
        outcome=status,
        actions=actions,
        expansions=expansions,
        backtracks=backtracks,
        verdict="PASS" if report.exit_code == 0 else "FAIL",
    )


HEADERS = ("Scenario", "Expected", "Outcome", "Actions", "Expansions", "Backtracks", "Verdict")


def _cells(row: ResultRow) -> tuple[str, ...]:
    return (row.name, row.expected, row.outcome, row.actions, str(row.expansions),
            str(row.backtracks), row.verdict)


def text_table(rows: list[ResultRow]) -> str:
    """A plain aligned table for the terminal."""
    table = [HEADERS, *(_cells(r) for r in rows)]
    widths = [max(len(line[i]) for line in table) for i in range(len(HEADERS))]
    lines = ["  ".join(cell.ljust(w) for cell, w in zip(line, widths, strict=True)).rstrip()
             for line in table]
    lines.insert(1, "  ".join("-" * w for w in widths))
    return "\n".join(lines)


def markdown_table(rows: list[ResultRow]) -> str:
    """A GitHub-flavoured Markdown table."""
    lines = ["| " + " | ".join(HEADERS) + " |",
             "| " + " | ".join("---" for _ in HEADERS) + " |"]
    lines += ["| " + " | ".join(_cells(r)) + " |" for r in rows]
    return "\n".join(lines)


def summary_line(rows: list[ResultRow]) -> str:
    passed = sum(r.verdict == "PASS" for r in rows)
    return f"{passed}/{len(rows)} scenarios behaved as expected"
