"""Recursive HTN planner with backtracking.

The planner keeps an ordered list of tasks still to do. It looks at the first
one:

* primitive task: simulate the action on the current state. If the action's
  preconditions fail, this branch fails.
* compound task: try its methods in preference order. For each applicable
  method, replace the task with the method's subtasks and keep planning with
  those subtasks followed by every task that was still waiting.

Because the remaining tasks travel with each choice, a failure anywhere later
in the plan (for example collect_supplies running out of rope) returns to the
most recent choice and the next method is tried. That is backtracking.

States are immutable, so every branch works on its own copy and a failed
branch cannot use up materials that another branch needs.

Return values of plan():
    list of action names -> a plan was found ([] means nothing needed doing)
    None                 -> every method was tried and none worked
    SearchLimitReached   -> raised when the search safeguard stopped the search
"""
from dataclasses import dataclass
from enum import Enum

from .trace import Trace
from .world import State


class UnknownTaskError(ValueError):
    """A task is neither a primitive action nor a compound task with methods."""


@dataclass(frozen=True)
class SearchLimits:
    """Safeguards that stop a runaway search.

    max_depth: deepest level of task decomposition allowed.
    max_expansions: total compound-task expansions allowed in one search.
    """

    max_depth: int = 40
    max_expansions: int = 5_000

    def __post_init__(self):
        for name in ("max_depth", "max_expansions"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")


@dataclass
class SearchStats:
    """Counters that describe how much work a search did."""

    expansions: int = 0
    actions_simulated: int = 0
    actions_rejected: int = 0
    methods_rejected: int = 0
    backtracks: int = 0
    cycles_blocked: int = 0
    deepest_level: int = 0


class Status(Enum):
    SUCCESS = "success"
    FAILURE = "failure"
    LIMIT_REACHED = "limit_reached"


@dataclass(frozen=True)
class PlanOutcome:
    """Everything a caller may want to know about one planning run."""

    status: Status
    plan: list[str] | None
    final_state: State | None
    stats: SearchStats
    reason: str = ""
    limit_name: str | None = None
    limit_value: int | None = None

    @property
    def succeeded(self) -> bool:
        return self.status is Status.SUCCESS


def plan(state: State, tasks: list[str], trace: Trace) -> list[str] | None:
    raise NotImplementedError("search is not implemented yet")
