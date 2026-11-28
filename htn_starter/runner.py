"""CLI for the HTN planner and independent plan validation.

Exit codes: 0 validated success or expected failure, 1 invalid input, invalid
plan or a result that disagrees with the scenario, 3 search limit reached.
"""
import argparse
from dataclasses import dataclass
from pathlib import Path

from .planner import SearchLimitReached, plan
from .scenarios import Scenario, load_scenario
from .trace import Trace
from .validation import PlanValidationError, validate_plan
from .world import State, display

DEFAULT = Path(__file__).resolve().parent.parent / "scenarios/02_bridge_repair.json"

EXIT_OK, EXIT_PROBLEM, EXIT_LIMIT = 0, 1, 3


@dataclass
class RunReport:
    """The result of planning one scenario and checking it."""

    scenario: Scenario
    trace: Trace
    plan: list[str] | None = None
    final_state: State | None = None
    message: str = ""
    exit_code: int = EXIT_OK


def run_scenario(scenario: Scenario, tasks: tuple[str, ...] = ("retrieve_supplies",)) -> RunReport:
    """Plan a scenario, validate any plan, and compare with its expectation."""
    report = RunReport(scenario, Trace())
    try:
        result = plan(scenario.state, list(tasks), report.trace)
    except SearchLimitReached as exc:
        report.message = f"Search stopped: {exc}. This is not proof that no plan exists."
        report.exit_code = EXIT_LIMIT
        return report
    if result is None:
        report.message = "Planner reported failure (None)."
        report.exit_code = EXIT_PROBLEM if scenario.expected_solvable else EXIT_OK
        return report
    report.plan = result
    try:
        report.final_state = validate_plan(scenario.state, result)
    except PlanValidationError as exc:
        report.message = f"Invalid plan: {exc}"
        report.exit_code = EXIT_PROBLEM
        return report
    report.message = f"Validated plan: {result}"
    if not scenario.expected_solvable:
        report.message += "\nUnexpected success: inspect the scenario's expected result."
        report.exit_code = EXIT_PROBLEM
    return report


def print_report(report: RunReport) -> None:
    scenario = report.scenario
    print(f"Scenario: {scenario.name} (expected solvable: {scenario.expected_solvable})")
    print(display(scenario.state))
    print(f"\nPlanning trace:\n{report.trace.render()}")
    print(report.message)
    if report.final_state is not None:
        print(display(report.final_state))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", nargs="?", type=Path, default=DEFAULT)
    args = parser.parse_args()
    try:
        scenario = load_scenario(args.scenario)
    except (OSError, ValueError, TypeError) as exc:
        print(f"Scenario error: {exc}")
        return EXIT_PROBLEM
    report = run_scenario(scenario)
    print_report(report)
    return report.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
