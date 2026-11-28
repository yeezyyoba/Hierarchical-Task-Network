"""HTN domain for the island-supplies mission.

Task hierarchy (methods are listed in preference order):

    retrieve_supplies
        mission_complete        -> []                          (nothing to do)
        return_with_supplies    -> [return_to_camp]
        full_trip               -> [prepare_resources, reach_island,
                                    collect_supplies, return_to_camp]

    prepare_resources
        gather_at_camp          -> [gather_materials]
        walk_back_and_gather    -> [move_to_camp, gather_materials]
        skip_preparation        -> []

    reach_island
        already_on_island       -> []
        cross_usable_bridge     -> [go_to_riverbank, cross_bridge]
        use_existing_raft       -> [go_to_riverbank, cross_raft]
        build_new_raft          -> [go_to_riverbank, build_raft, cross_raft]
        repair_and_cross_bridge -> [go_to_riverbank, repair_bridge, cross_bridge]

    go_to_riverbank
        already_at_riverbank    -> []
        walk_from_camp          -> [move_to_riverbank]
        raft_from_island        -> [cross_raft]

    return_to_camp
        already_at_camp         -> []
        walk_from_riverbank     -> [move_to_camp]
        cross_back_by_bridge    -> [cross_bridge, move_to_camp]
        cross_back_by_raft      -> [cross_raft, move_to_camp]

Second mission (same planner, extra methods):

    repair_bridge_and_return
        bridge_done_at_camp     -> []
        fix_bridge_and_go_home  -> [prepare_resources, ensure_bridge_usable,
                                    return_to_camp]

    ensure_bridge_usable
        bridge_already_usable   -> []
        repair_at_riverbank     -> [go_to_riverbank, repair_bridge]

Methods only describe how a task breaks down. They never apply effects:
the planner simulates the primitive actions and finds out whether the whole
decomposition works.
"""
from dataclasses import dataclass
from typing import Callable
from .actions import ACTIONS
from .world import State

Method = Callable[[State], list[str] | None]

# A requirement pairs a test on the state with the reason shown when it fails.
Requirement = tuple[Callable[[State], bool], str]


@dataclass(frozen=True)
class HTNMethod:
    """One way to decompose a compound task.

    Calling the method with a state returns its subtasks when every
    requirement holds, or None when the method does not apply. An empty list
    is a valid result: the method applies and nothing needs doing.
    """

    name: str
    task: str
    requirements: tuple[Requirement, ...]
    subtasks: tuple[str, ...]

    def why_not_applicable(self, state: State) -> str | None:
        """Return the first failed requirement's reason, or None if all hold."""
        for test, reason in self.requirements:
            if not test(state):
                return reason
        return None

    def __call__(self, state: State) -> list[str] | None:
        if self.why_not_applicable(state) is not None:
            return None
        return list(self.subtasks)

    @property
    def __name__(self) -> str:  # lets plain functions and HTNMethod share code
        return self.name


# Requirement builders. Each returns (test, reason) so the trace can say
# exactly why a method was rejected.
def at(location: str) -> Requirement:
    return (lambda s: s.location == location, f"must be at {location}")


def not_at(location: str) -> Requirement:
    return (lambda s: s.location != location, f"already at {location}")


def wood_at_least(n: int) -> Requirement:
    return (lambda s: s.wood >= n, f"need at least {n} wood")


def rope_at_least(n: int) -> Requirement:
    return (lambda s: s.rope >= n, f"need at least {n} rope")


def store_not_empty() -> Requirement:
    return (lambda s: s.store_wood + s.store_rope > 0, "camp store is empty")


def bridge_usable() -> Requirement:
    return (lambda s: s.bridge_usable, "bridge is broken")


def bridge_broken() -> Requirement:
    return (lambda s: not s.bridge_usable, "bridge is already usable")


def raft_at(location: str) -> Requirement:
    return (lambda s: s.raft_location == location, f"no raft at {location}")


def no_raft() -> Requirement:
    return (lambda s: s.raft_location is None, "a raft already exists")


def supplies_collected(expected: bool = True) -> Requirement:
    reason = "supplies not collected yet" if expected else "supplies already collected"
    return (lambda s: s.supplies_collected is expected, reason)

# Compound task names.
RETRIEVE_SUPPLIES = "retrieve_supplies"
PREPARE_RESOURCES = "prepare_resources"
REACH_ISLAND = "reach_island"
GO_TO_RIVERBANK = "go_to_riverbank"
RETURN_TO_CAMP = "return_to_camp"
# Second mission.
REPAIR_BRIDGE_AND_RETURN = "repair_bridge_and_return"
ENSURE_BRIDGE_USABLE = "ensure_bridge_usable"

# --- retrieve_supplies -------------------------------------------------------

mission_complete = HTNMethod(
    name="mission_complete",
    task=RETRIEVE_SUPPLIES,
    requirements=(supplies_collected(True), at("camp")),
    subtasks=(),
)

return_with_supplies = HTNMethod(
    name="return_with_supplies",
    task=RETRIEVE_SUPPLIES,
    requirements=(supplies_collected(True), not_at("camp")),
    subtasks=(RETURN_TO_CAMP,),
)

full_trip = HTNMethod(
    name="full_trip",
    task=RETRIEVE_SUPPLIES,
    requirements=(supplies_collected(False),),
    subtasks=(PREPARE_RESOURCES, REACH_ISLAND, "collect_supplies", RETURN_TO_CAMP),
)

# --- prepare_resources -------------------------------------------------------

gather_at_camp = HTNMethod(
    name="gather_at_camp",
    task=PREPARE_RESOURCES,
    requirements=(at("camp"), store_not_empty()),
    subtasks=("gather_materials",),
)

walk_back_and_gather = HTNMethod(
    name="walk_back_and_gather",
    task=PREPARE_RESOURCES,
    requirements=(at("riverbank"), store_not_empty()),
    subtasks=("move_to_camp", "gather_materials"),
)

skip_preparation = HTNMethod(
    name="skip_preparation",
    task=PREPARE_RESOURCES,
    requirements=(),
    subtasks=(),
)

# --- go_to_riverbank (shared helper task) -------------------------------------

already_at_riverbank = HTNMethod(
    name="already_at_riverbank",
    task=GO_TO_RIVERBANK,
    requirements=(at("riverbank"),),
    subtasks=(),
)

walk_from_camp = HTNMethod(
    name="walk_from_camp",
    task=GO_TO_RIVERBANK,
    requirements=(at("camp"),),
    subtasks=("move_to_riverbank",),
)

raft_from_island = HTNMethod(
    name="raft_from_island",
    task=GO_TO_RIVERBANK,
    requirements=(at("island"), raft_at("island")),
    subtasks=("cross_raft",),
)

# --- reach_island ------------------------------------------------------------

already_on_island = HTNMethod(
    name="already_on_island",
    task=REACH_ISLAND,
    requirements=(at("island"),),
    subtasks=(),
)

cross_usable_bridge = HTNMethod(
    name="cross_usable_bridge",
    task=REACH_ISLAND,
    requirements=(not_at("island"), bridge_usable()),
    subtasks=(GO_TO_RIVERBANK, "cross_bridge"),
)

use_existing_raft = HTNMethod(
    name="use_existing_raft",
    task=REACH_ISLAND,
    requirements=(not_at("island"), raft_at("riverbank")),
    subtasks=(GO_TO_RIVERBANK, "cross_raft"),
)

# Tried before bridge repair on purpose (see docs/STARTER_BRIEF.md). Building
# a raft is often legal but spends rope that collect_supplies needs later, so
# this method is what makes backtracking necessary in scenario 02.
build_new_raft = HTNMethod(
    name="build_new_raft",
    task=REACH_ISLAND,
    requirements=(not_at("island"), no_raft(), wood_at_least(1), rope_at_least(1)),
    subtasks=(GO_TO_RIVERBANK, "build_raft", "cross_raft"),
)

repair_and_cross_bridge = HTNMethod(
    name="repair_and_cross_bridge",
    task=REACH_ISLAND,
    requirements=(not_at("island"), bridge_broken(), wood_at_least(2)),
    subtasks=(GO_TO_RIVERBANK, "repair_bridge", "cross_bridge"),
)

# --- return_to_camp ----------------------------------------------------------

already_at_camp = HTNMethod(
    name="already_at_camp",
    task=RETURN_TO_CAMP,
    requirements=(at("camp"),),
    subtasks=(),
)

walk_from_riverbank = HTNMethod(
    name="walk_from_riverbank",
    task=RETURN_TO_CAMP,
    requirements=(at("riverbank"),),
    subtasks=("move_to_camp",),
)

cross_back_by_bridge = HTNMethod(
    name="cross_back_by_bridge",
    task=RETURN_TO_CAMP,
    requirements=(at("island"), bridge_usable()),
    subtasks=("cross_bridge", "move_to_camp"),
)

cross_back_by_raft = HTNMethod(
    name="cross_back_by_raft",
    task=RETURN_TO_CAMP,
    requirements=(at("island"), raft_at("island")),
    subtasks=("cross_raft", "move_to_camp"),
)

# Methods for each compound task, in the order the planner tries them.
# Order matters: the first method whose requirements hold is tried first, and
# later methods are only reached by backtracking.
# --- ensure_bridge_usable (second mission) -------------------------------------

bridge_already_usable = HTNMethod(
    name="bridge_already_usable",
    task=ENSURE_BRIDGE_USABLE,
    requirements=(bridge_usable(),),
    subtasks=(),
)

repair_at_riverbank = HTNMethod(
    name="repair_at_riverbank",
    task=ENSURE_BRIDGE_USABLE,
    requirements=(bridge_broken(), wood_at_least(2)),
    subtasks=(GO_TO_RIVERBANK, "repair_bridge"),
)

# --- repair_bridge_and_return (second mission) ---------------------------------

bridge_done_at_camp = HTNMethod(
    name="bridge_done_at_camp",
    task=REPAIR_BRIDGE_AND_RETURN,
    requirements=(bridge_usable(), at("camp")),
    subtasks=(),
)

fix_bridge_and_go_home = HTNMethod(
    name="fix_bridge_and_go_home",
    task=REPAIR_BRIDGE_AND_RETURN,
    requirements=(),
    subtasks=(PREPARE_RESOURCES, ENSURE_BRIDGE_USABLE, RETURN_TO_CAMP),
)

METHODS: dict[str, list[Method]] = {
    RETRIEVE_SUPPLIES: [mission_complete, return_with_supplies, full_trip],
    PREPARE_RESOURCES: [gather_at_camp, walk_back_and_gather, skip_preparation],
    REACH_ISLAND: [
        already_on_island,
        cross_usable_bridge,
        use_existing_raft,
        build_new_raft,
        repair_and_cross_bridge,
    ],
    GO_TO_RIVERBANK: [already_at_riverbank, walk_from_camp, raft_from_island],
    RETURN_TO_CAMP: [
        already_at_camp,
        walk_from_riverbank,
        cross_back_by_bridge,
        cross_back_by_raft,
    ],
    ENSURE_BRIDGE_USABLE: [bridge_already_usable, repair_at_riverbank],
    REPAIR_BRIDGE_AND_RETURN: [bridge_done_at_camp, fix_bridge_and_go_home],
}


def is_primitive(task: str) -> bool:
    """A primitive task is one of the simulator's actions."""
    return task in ACTIONS


def is_compound(task: str) -> bool:
    """A compound task has at least one registered method."""
    return task in METHODS


def method_name(method: Method) -> str:
    return getattr(method, "__name__", repr(method))


def why_method_not_applicable(method: Method, state: State) -> str:
    """Explain why a method returned None, as precisely as the method allows."""
    explain = getattr(method, "why_not_applicable", None)
    reason = explain(state) if callable(explain) else None
    return reason or "method conditions not met"


class DomainError(ValueError):
    """The method registry is inconsistent."""


def check_methods_are_valid(methods: dict[str, list[Method]] | None = None) -> None:
    """Raise DomainError if the registry has mistakes a planner would trip on.

    Checks that compound names do not shadow primitive actions, that every
    compound task has at least one method, that each HTNMethod is filed under
    its own task, and that every fixed subtask is a known task.
    """
    methods = METHODS if methods is None else methods
    problems: list[str] = []
    for task, options in methods.items():
        if task in ACTIONS:
            problems.append(f"{task!r} is both a primitive action and a compound task")
        if not options:
            problems.append(f"{task!r} has no methods")
        for method in options:
            if isinstance(method, HTNMethod):
                if method.task != task:
                    problems.append(f"{method.name!r} is registered under {task!r} "
                                    f"but declares task {method.task!r}")
                for sub in method.subtasks:
                    if sub not in ACTIONS and sub not in methods:
                        problems.append(f"{method.name!r} uses unknown subtask {sub!r}")
    if problems:
        raise DomainError("; ".join(problems))


def task_hierarchy(root: str, methods: dict[str, list[Method]] | None = None) -> list[dict]:
    """Compound tasks reachable from `root`, in breadth-first order, with their methods.

    Used by the viewer to draw the task tree. Methods are scanned last to
    first, so the main method (listed last, e.g. full_trip) sets the order:
    prepare, reach, return. Only HTNMethod subtasks are followed; plain-function
    methods are listed with no fixed subtasks.
    """
    methods = METHODS if methods is None else methods
    order, queue = [], [root]
    while queue:
        task = queue.pop(0)
        if task in order or task not in methods:
            continue
        order.append(task)
        for method in reversed(methods[task]):
            for sub in getattr(method, "subtasks", ()):
                if sub in methods and sub not in order:
                    queue.append(sub)
    return [{"task": task,
             "methods": [{"name": method_name(m), "subtasks": list(getattr(m, "subtasks", ()))}
                         for m in methods[task]]}
            for task in order]
