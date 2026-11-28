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
from .trace import Trace
from .world import State


class UnknownTaskError(ValueError):
    """A task is neither a primitive action nor a compound task with methods."""


def plan(state: State, tasks: list[str], trace: Trace) -> list[str] | None:
    raise NotImplementedError("search is not implemented yet")
