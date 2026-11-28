"""Scripted walkthrough for the live demo: python3 -m htn_starter.demo_walkthrough

(htn_starter/demo.py is the instructor's manual simulator demo; this file is
the planner walkthrough.)

Each step prints a short heading, what to look for, and the evidence.
Run with --pause to wait for Enter between steps.
"""
import argparse
from pathlib import Path

from .compare_planners import compare_htn_and_greedy, comparison_table
from .domain import METHODS, method_name
from .greedy_planner import greedy_plan_with_details
from .missions import BRIDGE
from .planner import SearchLimits, plan_with_details
from .scenarios import load_scenario
from .trace import Trace
from .validation import validate_plan
from .world import State, display

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "scenarios"


def heading(number: int, title: str, look_for: str) -> None:
    print(f"\n{'=' * 72}\n{number}. {title}\n   Look for: {look_for}\n{'=' * 72}")


def show_task_hierarchy() -> None:
    heading(1, "The task hierarchy", "compound tasks and their methods, in order")
    for task, methods in METHODS.items():
        print(f"  {task}: " + ", ".join(method_name(m) for m in methods))


def show_direct_success() -> None:
    heading(2, "Direct success: scenario 01 (working bridge)",
            "the first applicable method works; no backtracking")
    case = load_scenario(PUBLIC / "01_working_bridge.json")
    outcome = plan_with_details(case.state, ["retrieve_supplies"])
    print(f"  Plan: {outcome.plan}\n  Backtracks: {outcome.stats.backtracks}")


def show_backtracking() -> None:
    heading(3, "Backtracking: scenario 02 (the rope trap)",
            "raft chosen, collect fails for lack of rope, state restored, bridge repaired")
    case = load_scenario(PUBLIC / "02_bridge_repair.json")
    print(display(case.state))
    trace = Trace()
    outcome = plan_with_details(case.state, ["retrieve_supplies"], trace)
    keep = ("reach_island", "build_raft", "cross_raft", "collect_supplies", "repair_bridge",
            "[plan]")
    print("\n  Trace (lines about the crossing decision):")
    for line in trace.lines:
        if any(k in line for k in keep):
            print("  " + line)
    final = validate_plan(case.state, outcome.plan)
    print(f"\n  Validator replayed the plan. Final state:\n{display(final)}")


def show_greedy_vs_htn() -> None:
    heading(4, "Greedy versus HTN", "same method order; greedy fails only on the rope trap")
    case = load_scenario(PUBLIC / "02_bridge_repair.json")
    greedy = greedy_plan_with_details(case.state, ["retrieve_supplies"])
    print(f"  Greedy on scenario 02: {greedy.plan}  (stopped after the raft choice)")
    rows = [compare_htn_and_greedy(load_scenario(p)) for p in sorted(PUBLIC.glob("*.json"))]
    print(comparison_table(rows))


def show_impossible_case() -> None:
    heading(5, "Impossible: scenario 04 (1 wood, 1 rope)",
            "every option tried, then None, never a partial plan")
    case = load_scenario(PUBLIC / "04_insufficient_rope.json")
    outcome = plan_with_details(case.state, ["retrieve_supplies"])
    print(f"  Result: {outcome.plan}  ({outcome.reason}; {outcome.stats.backtracks} backtracks)")


def show_search_limit() -> None:
    heading(6, "Search safeguard", "a limit stop is reported differently from failure")
    case = load_scenario(PUBLIC / "02_bridge_repair.json")
    outcome = plan_with_details(case.state, ["retrieve_supplies"],
                            limits=SearchLimits(max_expansions=3))
    print(f"  Status: {outcome.status.value}  ({outcome.reason})")
    print("  plan() raises SearchLimitReached here instead of returning None.")


def show_second_mission() -> None:
    heading(7, "Second mission: repair_bridge_and_return",
            "same planner, new methods and goal")
    for start in (State(bridge_usable=True), State(store_wood=2), State(wood=1)):
        result = plan_with_details(start, [BRIDGE.task]).plan
        print(f"  wood={start.wood}, store_wood={start.store_wood}, "
              f"bridge_usable={start.bridge_usable}: {result}")


STEPS = (
    show_task_hierarchy,
    show_direct_success,
    show_backtracking,
    show_greedy_vs_htn,
    show_impossible_case,
    show_search_limit,
    show_second_mission,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pause", action="store_true", help="wait for Enter between steps")
    args = parser.parse_args()
    for i, step in enumerate(STEPS):
        step()
        if args.pause and i < len(STEPS) - 1:
            input("\n[Enter for the next step] ")
    print("\nDone.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
