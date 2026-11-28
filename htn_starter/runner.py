"""CLI for the HTN planner and independent plan validation.

Exit codes: 0 validated success or expected failure, 1 invalid input, invalid
plan or a result that disagrees with the scenario, 3 search limit reached.
"""
import argparse
from dataclasses import dataclass
from pathlib import Path

from .planner import PlanOutcome, SearchLimits, Status, plan_detailed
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
    outcome: PlanOutcome | None = None
    plan: list[str] | None = None
    final_state: State | None = None
    message: str = ""
    exit_code: int = EXIT_OK


def run_scenario(scenario: Scenario, tasks: tuple[str, ...] = ("retrieve_supplies",), *,
                 limits: SearchLimits | None = None) -> RunReport:
    """Plan a scenario, validate any plan, and compare with its expectation."""
    report = RunReport(scenario, Trace())
    outcome = plan_detailed(scenario.state, list(tasks), report.trace, limits=limits)
    report.outcome = outcome
    if outcome.status is Status.LIMIT_REACHED:
        report.message = (f"Search stopped: {outcome.reason}. "
                          "This is not proof that no plan exists.")
        report.exit_code = EXIT_LIMIT
        return report
    result = outcome.plan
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


def format_stats(outcome: PlanOutcome) -> str:
    st = outcome.stats
    return (f"Search: {st.expansions} expansions, {st.actions_simulated} actions simulated, "
            f"{st.actions_rejected} rejected, {st.methods_rejected} methods rejected, "
            f"{st.backtracks} backtracks, {st.cycles_blocked} cycles blocked, "
            f"deepest level {st.deepest_level}")


def print_report(report: RunReport, *, show_trace: bool = True,
                 show_stats: bool = False) -> None:
    scenario = report.scenario
    print(f"Scenario: {scenario.name} (expected solvable: {scenario.expected_solvable})")
    print(display(scenario.state))
    if show_trace:
        print(f"\nPlanning trace:\n{report.trace.render()}")
    else:
        print()
    print(report.message)
    if report.final_state is not None:
        print(display(report.final_state))
    if show_stats and report.outcome is not None:
        print(format_stats(report.outcome))


def save_trace(report: RunReport, path: Path) -> None:
    """Write the scenario name, trace and result to a text file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"Scenario: {report.scenario.name}\n\n{report.trace.render()}\n\n"
                    f"{report.message}\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", nargs="?", type=Path, default=DEFAULT)
    defaults = SearchLimits()
    parser.add_argument("--max-depth", type=int, default=defaults.max_depth,
                        help=f"deepest decomposition level (default {defaults.max_depth})")
    parser.add_argument("--max-expansions", type=int, default=defaults.max_expansions,
                        help=f"compound-task expansion budget (default {defaults.max_expansions})")
    parser.add_argument("-q", "--quiet", action="store_true", help="hide the planning trace")
    parser.add_argument("--stats", action="store_true", help="print search statistics")
    parser.add_argument("--trace-out", type=Path, metavar="FILE",
                        help="also write the planning trace to FILE")
    args = parser.parse_args()
    try:
        limits = SearchLimits(args.max_depth, args.max_expansions)
    except ValueError as exc:
        parser.error(str(exc))
    try:
        scenario = load_scenario(args.scenario)
    except (OSError, ValueError, TypeError) as exc:
        print(f"Scenario error: {exc}")
        return EXIT_PROBLEM
    report = run_scenario(scenario, limits=limits)
    print_report(report, show_trace=not args.quiet, show_stats=args.stats)
    if args.trace_out:
        save_trace(report, args.trace_out)
    return report.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
