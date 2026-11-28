"""Shared helpers for planner tests."""
from pathlib import Path

from htn_starter.planner import plan
from htn_starter.scenarios import Scenario, load_scenario
from htn_starter.trace import Trace
from htn_starter.validation import validate_plan
from htn_starter.world import State

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_DIR = ROOT / "scenarios"


def public_scenarios() -> list[tuple[Path, Scenario]]:
    return [(p, load_scenario(p)) for p in sorted(PUBLIC_DIR.glob("*.json"))]


def scenario(name: str) -> Scenario:
    """Load a public scenario by its file stem, e.g. '02_bridge_repair'."""
    return load_scenario(PUBLIC_DIR / f"{name}.json")


def plan_with_trace(state: State, tasks=("retrieve_supplies",), **kwargs):
    """Plan the given tasks; return (result, trace lines)."""
    trace = Trace()
    result = plan(state, list(tasks), trace, **kwargs)
    return result, trace.lines


def first_index(lines: list[str], *needles: str) -> int:
    """Index of the first trace line containing every needle, or -1."""
    for i, line in enumerate(lines):
        if all(n in line for n in needles):
            return i
    return -1


__all__ = ["public_scenarios", "scenario", "plan_with_trace", "first_index",
           "validate_plan", "State", "Trace", "plan"]
