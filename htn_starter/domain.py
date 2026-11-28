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

    return_to_camp
        already_at_camp         -> []
        walk_from_riverbank     -> [move_to_camp]
        cross_back_by_bridge    -> [cross_bridge, move_to_camp]
        cross_back_by_raft      -> [cross_raft, move_to_camp]

Methods only describe how a task breaks down. They never apply effects:
the planner simulates the primitive actions and finds out whether the whole
decomposition works.
"""
from typing import Callable
from .world import State

Method = Callable[[State], list[str] | None]

# Compound task names.
RETRIEVE_SUPPLIES = "retrieve_supplies"
PREPARE_RESOURCES = "prepare_resources"
REACH_ISLAND = "reach_island"
GO_TO_RIVERBANK = "go_to_riverbank"
RETURN_TO_CAMP = "return_to_camp"

METHODS: dict[str, list[Method]] = {
    RETRIEVE_SUPPLIES: [],
    PREPARE_RESOURCES: [],
    REACH_ISLAND: [],
    GO_TO_RIVERBANK: [],
    RETURN_TO_CAMP: [],
}
