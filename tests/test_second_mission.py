"""Second mission: repair_bridge_and_return, planned by the unchanged planner."""
import unittest

from htn_starter.missions import BRIDGE, MISSIONS, bridge_mission_success
from htn_starter.planner import plan
from htn_starter.trace import Trace
from htn_starter.validation import PlanValidationError, validate_plan
from htn_starter.world import State


def plan_bridge(state: State):
    trace = Trace()
    return plan(state, [BRIDGE.task], trace), trace.lines


class BridgeMissionGoalTests(unittest.TestCase):
    def test_goal_needs_usable_bridge_and_camp(self):
        self.assertTrue(bridge_mission_success(State(bridge_usable=True)))
        self.assertFalse(bridge_mission_success(State()))
        self.assertFalse(bridge_mission_success(State(location="riverbank", bridge_usable=True)))

    def test_supplies_are_not_required(self):
        self.assertTrue(bridge_mission_success(State(bridge_usable=True,
                                                     supplies_collected=False)))

    def test_mission_is_registered(self):
        self.assertIs(MISSIONS["repair_bridge_and_return"], BRIDGE)


class BridgeMissionPlanningTests(unittest.TestCase):
    def assert_solves(self, state: State, expected: list[str]):
        result, _ = plan_bridge(state)
        self.assertEqual(result, expected)
        final = validate_plan(state, result, goal=BRIDGE.goal)
        self.assertTrue(BRIDGE.goal(final))

    def test_already_usable_bridge_at_camp_needs_no_actions(self):
        self.assert_solves(State(bridge_usable=True), [])

    def test_already_usable_bridge_from_island_just_returns(self):
        self.assert_solves(State(location="island", bridge_usable=True),
                           ["cross_bridge", "move_to_camp"])

    def test_wood_in_inventory_repairs_and_returns(self):
        self.assert_solves(State(wood=2), ["move_to_riverbank", "repair_bridge",
                                           "move_to_camp"])

    def test_store_materials_are_gathered_first(self):
        self.assert_solves(State(store_wood=2),
                           ["gather_materials", "move_to_riverbank", "repair_bridge",
                            "move_to_camp"])

    def test_inventory_and_store_wood_combine(self):
        self.assert_solves(State(wood=1, store_wood=1),
                           ["gather_materials", "move_to_riverbank", "repair_bridge",
                            "move_to_camp"])

    def test_island_start_uses_the_raft_to_reach_the_riverbank(self):
        self.assert_solves(State(location="island", raft_location="island", wood=2),
                           ["cross_raft", "repair_bridge", "move_to_camp"])

    def test_insufficient_wood_is_impossible(self):
        result, lines = plan_bridge(State(wood=1, rope=5))
        self.assertIsNone(result)
        self.assertTrue(any("repair_at_riverbank: need at least 2 wood" in line
                            for line in lines))

    def test_rope_does_not_matter_for_this_mission(self):
        result, _ = plan_bridge(State(wood=2, rope=0))
        self.assertIsNotNone(result)

    def test_supplies_mission_goal_rejects_a_bridge_plan(self):
        result, _ = plan_bridge(State(wood=2))
        with self.assertRaises(PlanValidationError):
            validate_plan(State(wood=2), result)  # default goal: supplies at camp
