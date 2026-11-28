"""Record a planning run as JSON-ready data for the viewer.

record_planning_run() runs the real planner with an event listener and returns
every event, with the world state at that moment, plus the final result.
"""
from dataclasses import asdict

from .missions import SUPPLIES, Mission
from .planner import PlanEvent, SearchLimits, plan_with_details
from .world import State


def state_to_dict(state: State | None) -> dict | None:
    return None if state is None else asdict(state)


def state_from_dict(data: dict) -> State:
    """Build a State from JSON data; unknown keys or bad values raise ValueError."""
    if not isinstance(data, dict):
        raise ValueError("state must be an object")
    unknown = set(data) - set(State.__dataclass_fields__)
    if unknown:
        raise ValueError(f"unknown state fields: {sorted(unknown)}")
    return State(**data)


def event_to_dict(index: int, event: PlanEvent) -> dict:
    return {
        "index": index,
        "kind": event.kind,
        "depth": event.depth,
        "task": event.task,
        "method": event.method,
        "detail": event.detail,
        "subtasks": list(event.subtasks),
        "state": state_to_dict(event.state),
        "plan": None if event.plan is None else list(event.plan),
    }


def record_planning_run(state: State, mission: Mission = SUPPLIES, *, greedy: bool = False,
                        limits: SearchLimits | None = None) -> dict:
    """Run the planner once and return its events and result as plain data."""
    events: list[PlanEvent] = []
    outcome = plan_with_details(state, [mission.task], limits=limits, greedy=greedy,
                                on_event=events.append)
    st = outcome.stats
    return {
        "mission": mission.name,
        "planner": "greedy" if greedy else "htn",
        "start_state": state_to_dict(state),
        "events": [event_to_dict(i, e) for i, e in enumerate(events)],
        "result": {
            "status": outcome.status.value,
            "plan": outcome.plan,
            "reason": outcome.reason,
            "goal_met": outcome.final_state is not None and mission.goal(outcome.final_state),
            "stats": {"expansions": st.expansions, "backtracks": st.backtracks,
                      "actions_simulated": st.actions_simulated,
                      "methods_rejected": st.methods_rejected},
        },
    }
