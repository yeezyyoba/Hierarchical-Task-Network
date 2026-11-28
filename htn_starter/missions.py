"""Missions: a top-level task for the planner plus the goal that checks it.

The planner only decomposes tasks. The goal predicate is what the validator
uses afterwards to confirm that a plan really achieves the mission.
"""
from dataclasses import dataclass
from typing import Callable

from .world import State, mission_success


@dataclass(frozen=True)
class Mission:
    name: str
    task: str
    goal: Callable[[State], bool]
    description: str


SUPPLIES = Mission(
    name="retrieve_supplies",
    task="retrieve_supplies",
    goal=mission_success,
    description="collect supplies from the island and return to camp",
)

def bridge_mission_success(state: State) -> bool:
    """Second mission: the bridge is usable and the character is back at camp."""
    return state.bridge_usable and state.location == "camp"


BRIDGE = Mission(
    name="repair_bridge_and_return",
    task="repair_bridge_and_return",
    goal=bridge_mission_success,
    description="make the bridge usable and be back at camp (no supplies needed)",
)

MISSIONS: dict[str, Mission] = {m.name: m for m in (SUPPLIES, BRIDGE)}
