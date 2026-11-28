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
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable

from .actions import ACTIONS, ActionError, apply_action
from .domain import METHODS, Method, why_method_not_applicable, method_name
from .trace import Trace
from .world import State


class UnknownTaskError(ValueError):
    """A task is neither a primitive action nor a compound task with methods."""


class SearchLimitReached(RuntimeError):
    """The search safeguard stopped planning before an answer was found.

    This is not the same as failure: failure means every option was explored
    and none worked, while this means the planner gave up early.
    """

    def __init__(self, limit: str, value: int, stats: "SearchStats"):
        super().__init__(f"search limit reached: {limit} = {value}")
        self.limit = limit
        self.value = value
        self.stats = stats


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
    limit_name: str | None = None
    limit_value: int | None = None

    @property
    def succeeded(self) -> bool:
        return self.status is Status.SUCCESS


@dataclass(frozen=True)
class PlanEvent:
    """One step of the search, reported to an optional listener as it happens.

    kind is one of: expand, method_rejected, method_chosen, action_ok,
    action_failed, backtrack, task_failed, cycle, result.
    state is the world at that moment: after the action for action_ok, and the
    restored state for backtrack.
    """

    kind: str
    depth: int = 0
    task: str = ""
    method: str = ""
    detail: str = ""
    subtasks: tuple[str, ...] = ()
    state: State | None = None
    plan: tuple[str, ...] | None = None


EventListener = Callable[[PlanEvent], None]


@dataclass(frozen=True)
class _PendingTask:
    """A task waiting to be planned, with where it sits in the hierarchy."""

    task: str
    depth: int
    # (compound task, state) pairs already being expanded above this task.
    ancestors: frozenset = field(default_factory=frozenset)


def describe_state(state: State) -> str:
    """One-line state summary used in backtrack messages."""
    raft = state.raft_location or "none"
    bridge = "usable" if state.bridge_usable else "broken"
    return (f"at {state.location}, {state.wood} wood, {state.rope} rope, "
            f"bridge {bridge}, raft {raft}")


class _SearchLimitHit(Exception):
    def __init__(self, limit: str, value: int):
        self.limit = limit
        self.value = value


class _HTNSearch:
    def __init__(self, methods: dict[str, list[Method]], limits: SearchLimits,
                 trace: Trace, greedy: bool = False,
                 on_event: EventListener | None = None):
        self.methods = methods
        self.on_event = on_event
        self.limits = limits
        self.trace = trace
        # Greedy mode: keep the first applicable method even if it fails later.
        self.greedy = greedy
        self.stats = SearchStats()

    def emit(self, kind: str, **fields) -> None:
        """Report a structured event to the listener, if there is one."""
        if self.on_event is not None:
            self.on_event(PlanEvent(kind, **fields))

    def solve_tasks(self, state: State, tasks: tuple[_PendingTask, ...]):
        """Return (plan, final_state) or None if no decomposition works."""
        if not tasks:
            return [], state
        head, rest = tasks[0], tasks[1:]
        self.stats.deepest_level = max(self.stats.deepest_level, head.depth)
        if head.depth > self.limits.max_depth:
            raise _SearchLimitHit("max_depth", self.limits.max_depth)
        if head.task in self.methods:
            return self.expand_compound_task(state, head, rest)
        if head.task not in ACTIONS:
            # A method produced a subtask nobody defined: a domain bug, not a
            # planning failure, so stop loudly instead of returning None.
            raise UnknownTaskError(f"unknown subtask: {head.task!r}")
        return self.apply_primitive_action(state, head, rest)

    def apply_primitive_action(self, state: State, head: _PendingTask,
                               rest: tuple[_PendingTask, ...]):
        try:
            after = apply_action(state, head.task)
        except ActionError as exc:
            self.stats.actions_rejected += 1
            self.trace.record("condition_failed", f"action {exc}", head.depth)
            self.emit("action_failed", depth=head.depth, task=head.task,
                      detail=str(exc).split(": ", 1)[-1], state=state)
            return None
        self.stats.actions_simulated += 1
        self.trace.record("expand", f"action {head.task} -> ok", head.depth)
        self.emit("action_ok", depth=head.depth, task=head.task, state=after)
        found = self.solve_tasks(after, rest)
        if found is None:
            return None
        steps, final = found
        return [head.task, *steps], final

    def expand_compound_task(self, state: State, head: _PendingTask,
                             rest: tuple[_PendingTask, ...]):
        # Expanding the same task in the same state inside itself can only
        # repeat forever, so that branch is cut off as a failure.
        key = (head.task, state)
        if key in head.ancestors:
            self.stats.cycles_blocked += 1
            self.trace.record("condition_failed",
                              f"{head.task}: cycle detected (same task, same state)",
                              head.depth)
            self.emit("cycle", depth=head.depth, task=head.task, state=state)
            return None
        self.stats.expansions += 1
        if self.stats.expansions > self.limits.max_expansions:
            raise _SearchLimitHit("max_expansions", self.limits.max_expansions)
        self.trace.record("expand", head.task, head.depth)
        self.emit("expand", depth=head.depth, task=head.task, state=state)
        ancestors = head.ancestors | {key}
        for method in self.methods[head.task]:
            name = method_name(method)
            subtasks = method(state)
            if subtasks is None:
                self.stats.methods_rejected += 1
                reason = why_method_not_applicable(method, state)
                self.trace.record("condition_failed", f"{head.task}.{name}: {reason}",
                                  head.depth + 1)
                self.emit("method_rejected", depth=head.depth + 1, task=head.task,
                          method=name, detail=reason, state=state)
                continue
            shown = ", ".join(subtasks) if subtasks else "nothing to do"
            self.trace.record("method", f"{head.task}.{name} -> [{shown}]", head.depth + 1)
            self.emit("method_chosen", depth=head.depth + 1, task=head.task, method=name,
                      subtasks=tuple(subtasks), state=state)
            children = tuple(_PendingTask(t, head.depth + 1, ancestors) for t in subtasks)
            # The subtasks come first, then every task that was still waiting, so
            # a failure later in the plan also brings us back here.
            found = self.solve_tasks(state, children + rest)
            if found is not None:
                return found
            self.stats.backtracks += 1
            if self.greedy:
                self.trace.record("backtrack",
                                  f"{head.task}.{name} failed; greedy search does not "
                                  "revisit earlier choices", head.depth + 1)
                self.emit("backtrack", depth=head.depth + 1, task=head.task, method=name,
                          detail="greedy: no other method is tried", state=state)
                return None
            # `state` is the unchanged state from before this method was tried,
            # so moving on to the next method is all it takes to undo the branch.
            self.trace.record("backtrack",
                              f"{head.task}.{name} led to a failure (here or in a later "
                              f"task); undoing its actions, back to: {describe_state(state)}",
                              head.depth + 1)
            self.emit("backtrack", depth=head.depth + 1, task=head.task, method=name,
                      detail="state restored; trying the next method", state=state)
        self.trace.record("condition_failed",
                          f"{head.task}: no remaining method leads to a complete plan",
                          head.depth)
        self.emit("task_failed", depth=head.depth, task=head.task,
                  detail="no remaining method leads to a complete plan", state=state)
        return None


def check_planner_inputs(state: State, tasks,
                         methods: dict[str, list[Method]]) -> tuple[str, ...]:
    if not isinstance(state, State):
        raise TypeError("state must be a State")
    if isinstance(tasks, str) or not isinstance(tasks, (list, tuple)):
        raise TypeError("tasks must be a list of task names")
    for task in tasks:
        if not isinstance(task, str):
            raise TypeError(f"task names must be strings, got {task!r}")
    check_tasks_are_known(tasks, methods)
    return tuple(tasks)


def check_tasks_are_known(tasks, methods: dict[str, list[Method]]) -> None:
    for task in tasks:
        if task not in ACTIONS and task not in methods:
            raise UnknownTaskError(f"unknown task: {task!r}")


def plan_with_details(state: State, tasks: list[str], trace: Trace | None = None, *,
                      methods: dict[str, list[Method]] | None = None,
                      limits: SearchLimits | None = None,
                      greedy: bool = False,
                      on_event: EventListener | None = None) -> PlanOutcome:
    """Plan and report the status, plan, final simulated state and statistics.

    Never raises SearchLimitReached: a stopped search is reported as
    Status.LIMIT_REACHED. Invalid input still raises TypeError or
    UnknownTaskError, because those are mistakes by the caller, not planning
    results.

    With greedy=True the search keeps the first applicable
    method for every compound task and never tries another one (greedy).

    on_event, if given, is called with a PlanEvent for every step of the
    search. It only observes: the search and its result are the same with or
    without it.
    """
    methods = METHODS if methods is None else methods
    limits = SearchLimits() if limits is None else limits
    trace = Trace() if trace is None else trace
    names = check_planner_inputs(state, tasks, methods)
    search = _HTNSearch(methods, limits, trace, greedy, on_event)
    try:
        found = search.solve_tasks(state, tuple(_PendingTask(t, 0) for t in names))
    except _SearchLimitHit as hit:
        reason = f"search limit reached: {hit.limit} = {hit.value}"
        trace.record("plan", f"STOPPED: {reason} (this is not a proof of failure)")
        search.emit("result", detail="limit_reached")
        return PlanOutcome(Status.LIMIT_REACHED, None, None, search.stats, reason,
                           hit.limit, hit.value)
    if found is None:
        if greedy:
            trace.record("plan", "FAILED: the greedy choices led to a dead end; returning None")
        else:
            trace.record("plan", "FAILED: no method combination works; returning None")
        search.emit("result", detail="failure")
        return PlanOutcome(Status.FAILURE, None, None, search.stats,
                           "every applicable method was tried")
    steps, final = found
    shown = ", ".join(steps) if steps else "empty plan, nothing to do"
    trace.record("plan", f"FOUND ({len(steps)} actions): [{shown}]")
    search.emit("result", detail="success", plan=tuple(steps), state=final)
    return PlanOutcome(Status.SUCCESS, steps, final, search.stats)


def plan(state: State, tasks: list[str], trace: Trace, *,
         methods: dict[str, list[Method]] | None = None,
         limits: SearchLimits | None = None) -> list[str] | None:
    """Return a list of primitive actions, or None if no plan exists.

    Raises SearchLimitReached if the safeguard stops the search, so a stopped
    search is never mistaken for an ordinary failure.
    """
    outcome = plan_with_details(state, tasks, trace, methods=methods, limits=limits)
    if outcome.status is Status.LIMIT_REACHED:
        raise SearchLimitReached(outcome.limit_name, outcome.limit_value, outcome.stats)
    return outcome.plan
