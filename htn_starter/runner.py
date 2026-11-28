"""CLI for the HTN planner and independent plan validation.

Give a scenario file to plan it with a full trace, or a directory (or --all)
to run every scenario in it and print a results table.

Exit codes: 0 validated success or expected failure, 1 invalid input, invalid
plan or a result that disagrees with the scenario, 3 search limit reached.
"""
import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from .compare_planners import compare_htn_and_greedy, comparison_table
from .event_recorder import record_planning_run
from .missions import MISSIONS, SUPPLIES, Mission
from .planner import PlanOutcome, SearchLimits, Status, plan_with_details
from .results_table import markdown_table, make_result_row, summary_line, text_table
from .scenarios import Scenario, load_scenario
from .trace import Trace
from .validation import PlanValidationError, validate_plan
from .world import State, display

ROOT = Path(__file__).resolve().parent.parent
DEFAULT = ROOT / "scenarios/02_bridge_repair.json"
PUBLIC_DIR = ROOT / "scenarios"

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


def run_scenario(scenario: Scenario, mission: Mission = SUPPLIES, *,
                 limits: SearchLimits | None = None, greedy: bool = False) -> RunReport:
    """Plan a scenario, validate any plan, and compare with its expectation.

    The mission decides the top-level task and the goal the validator checks.
    With greedy=True the greedy baseline plans instead of the HTN planner.
    """
    report = RunReport(scenario, Trace())
    outcome = plan_with_details(scenario.state, [mission.task], report.trace, limits=limits,
                            greedy=greedy)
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
        report.final_state = validate_plan(scenario.state, result, goal=mission.goal)
    except PlanValidationError as exc:
        report.message = f"Invalid plan: {exc}"
        report.exit_code = EXIT_PROBLEM
        return report
    report.message = f"Validated plan: {result}"
    if not scenario.expected_solvable:
        report.message += "\nUnexpected success: inspect the scenario's expected result."
        report.exit_code = EXIT_PROBLEM
    return report


def format_search_stats(outcome: PlanOutcome) -> str:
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
        print(format_search_stats(report.outcome))


def save_trace(report: RunReport, path: Path) -> None:
    """Write the scenario name, trace and result to a text file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"Scenario: {report.scenario.name}\n\n{report.trace.render()}\n\n"
                    f"{report.message}\n", encoding="utf-8")


def save_events(scenario: Scenario, mission: Mission, path: Path, *, greedy: bool,
                limits: SearchLimits) -> None:
    """Write the planner's events and result for one scenario as JSON."""
    run = record_planning_run(scenario.state, mission, greedy=greedy, limits=limits)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")


def run_all_scenarios_in_folder(directory: Path, limits: SearchLimits, *,
                                markdown: bool = False, trace_dir: Path | None = None,
                                greedy: bool = False, mission: Mission = SUPPLIES) -> int:
    """Run every *.json scenario in a directory and print a results table."""
    paths = sorted(directory.glob("*.json"))
    if not paths:
        print(f"Scenario error: no .json scenarios in {directory}")
        return EXIT_PROBLEM
    reports = []
    for path in paths:
        try:
            reports.append(run_scenario(load_scenario(path), mission, limits=limits,
                                        greedy=greedy))
        except (OSError, ValueError, TypeError) as exc:
            print(f"Scenario error in {path.name}: {exc}")
            return EXIT_PROBLEM
    if trace_dir is not None:
        for report in reports:
            save_trace(report, trace_dir / f"{report.scenario.name}.txt")
    rows = [make_result_row(r) for r in reports]
    print(markdown_table(rows) if markdown else text_table(rows))
    print(f"\n{summary_line(rows)}")
    return combined_exit_code(reports)


def compare_planners_in_folder(directory: Path, limits: SearchLimits, *,
                               markdown: bool = False) -> int:
    """Print HTN and greedy results side by side for every scenario."""
    paths = sorted(directory.glob("*.json"))
    if not paths:
        print(f"Scenario error: no .json scenarios in {directory}")
        return EXIT_PROBLEM
    rows = [compare_htn_and_greedy(load_scenario(p), limits=limits) for p in paths]
    print(comparison_table(rows, markdown=markdown))
    differ = [r.name for r in rows if not r.same_result]
    print(f"\nResults differ in {len(differ)} of {len(rows)} scenarios"
          + (f": {', '.join(differ)}" if differ else ""))
    return EXIT_OK


def combined_exit_code(reports: list[RunReport]) -> int:
    codes = {r.exit_code for r in reports}
    if EXIT_PROBLEM in codes:
        return EXIT_PROBLEM
    return EXIT_LIMIT if EXIT_LIMIT in codes else EXIT_OK


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", nargs="?", type=Path, default=DEFAULT)
    defaults = SearchLimits()
    parser.add_argument("--max-depth", type=int, default=defaults.max_depth,
                        help=f"deepest decomposition level (default {defaults.max_depth})")
    parser.add_argument("--max-expansions", type=int, default=defaults.max_expansions,
                        help=f"compound-task expansion budget (default {defaults.max_expansions})")
    parser.add_argument("--all", action="store_true",
                        help="run every public scenario and print a results table")
    parser.add_argument("--markdown", action="store_true",
                        help="with --all, print the results table as Markdown")
    parser.add_argument("--trace-dir", type=Path, metavar="DIR",
                        help="with --all, save one trace file per scenario in DIR")
    parser.add_argument("--mission", choices=sorted(MISSIONS), default=SUPPLIES.name,
                        help="which mission to plan (default retrieve_supplies)")
    parser.add_argument("--greedy", action="store_true",
                        help="use the greedy baseline (same method order, no backtracking)")
    parser.add_argument("--compare", action="store_true",
                        help="compare HTN and greedy on every scenario in a table")
    parser.add_argument("--export-events", type=Path, metavar="FILE",
                        help="also save every planner event with its state as JSON")
    parser.add_argument("-q", "--quiet", action="store_true", help="hide the planning trace")
    parser.add_argument("--stats", action="store_true", help="print search statistics")
    parser.add_argument("--trace-out", type=Path, metavar="FILE",
                        help="also write the planning trace to FILE")
    args = parser.parse_args()
    try:
        limits = SearchLimits(args.max_depth, args.max_expansions)
    except ValueError as exc:
        parser.error(str(exc))
    if args.compare:
        directory = args.scenario if args.scenario.is_dir() else PUBLIC_DIR
        return compare_planners_in_folder(directory, limits, markdown=args.markdown)
    if args.all or args.scenario.is_dir():
        return run_all_scenarios_in_folder(PUBLIC_DIR if args.all else args.scenario, limits,
                             markdown=args.markdown, trace_dir=args.trace_dir,
                             greedy=args.greedy, mission=MISSIONS[args.mission])
    try:
        scenario = load_scenario(args.scenario)
    except (OSError, ValueError, TypeError) as exc:
        print(f"Scenario error: {exc}")
        return EXIT_PROBLEM
    mission = MISSIONS[args.mission]
    report = run_scenario(scenario, mission, limits=limits, greedy=args.greedy)
    if mission is not SUPPLIES:
        print(f"Mission: {mission.name} ({mission.description})")
    if args.greedy:
        print("Planner: greedy baseline (never revisits an earlier method choice)")
    print_report(report, show_trace=not args.quiet, show_stats=args.stats)
    if args.trace_out:
        save_trace(report, args.trace_out)
    if args.export_events:
        save_events(scenario, mission, args.export_events, greedy=args.greedy, limits=limits)
    return report.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
