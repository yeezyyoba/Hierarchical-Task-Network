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

MISSIONS: dict[str, Mission] = {SUPPLIES.name: SUPPLIES}
