"""Greedy planner used as a baseline for comparison.

It uses the same domain, the same method order and the same action
simulation as the HTN planner. The only difference: for each compound task it
commits to the first method whose conditions hold and never comes back to try
another one, even when a later task fails. A choice that looks fine locally
can therefore sink the whole plan (scenario 02, the rope trap).
"""
from .domain import Method
from .planner import PlanOutcome, SearchLimitReached, SearchLimits, Status, plan_with_details
from .trace import Trace
from .world import State


def greedy_plan_with_details(state: State, tasks: list[str], trace: Trace | None = None, *,
                         methods: dict[str, list[Method]] | None = None,
                         limits: SearchLimits | None = None) -> PlanOutcome:
    """Greedy counterpart of planner.plan_with_details."""
    return plan_with_details(state, tasks, trace, methods=methods, limits=limits,
                         commit_to_first_method=True)


def greedy_plan(state: State, tasks: list[str], trace: Trace, *,
                methods: dict[str, list[Method]] | None = None,
                limits: SearchLimits | None = None) -> list[str] | None:
    """Same contract as planner.plan: a plan, [] for no work, or None."""
    outcome = greedy_plan_with_details(state, tasks, trace, methods=methods, limits=limits)
    if outcome.status is Status.LIMIT_REACHED:
        raise SearchLimitReached(outcome.limit_name, outcome.limit_value, outcome.stats)
    return outcome.plan
