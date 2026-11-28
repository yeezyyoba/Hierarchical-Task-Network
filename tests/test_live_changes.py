"""Predicted effects of small live changes (see docs/LIVE_CHANGE.md).

Each test makes one change to a public scenario's start state or to a rule and
checks the outcome predicted in the cheat sheet.
"""
import unittest
from dataclasses import replace

from htn_starter.planner import plan_detailed
from htn_starter.validation import validate_plan

from tests.helpers import scenario

RAFT_PLAN = ["move_to_riverbank", "build_raft", "cross_raft", "collect_supplies",
             "cross_raft", "move_to_camp"]
REPAIR_PLAN = ["move_to_riverbank", "repair_bridge", "cross_bridge", "collect_supplies",
               "cross_bridge", "move_to_camp"]


def run(name: str, methods=None, **changes):
    state = replace(scenario(name).state, **changes)
    outcome = plan_detailed(state, ["retrieve_supplies"], methods=methods)
    if outcome.plan is not None:
        validate_plan(state, outcome.plan)
    return outcome


class ResourceChangeTests(unittest.TestCase):
    def test_02_with_two_rope_uses_the_raft_without_backtracking(self):
        outcome = run("02_bridge_repair", rope=2)
        self.assertEqual(outcome.plan, RAFT_PLAN)
        self.assertEqual(outcome.stats.backtracks, 0)

    def test_02_with_one_wood_becomes_impossible(self):
        self.assertIsNone(run("02_bridge_repair", wood=1).plan)

    def test_02_with_three_wood_still_backtracks(self):
        outcome = run("02_bridge_repair", wood=3)
        self.assertEqual(outcome.plan, REPAIR_PLAN)
        self.assertEqual(outcome.stats.backtracks, 2)

    def test_02_with_a_store_rope_gathers_and_rafts(self):
        self.assertEqual(run("02_bridge_repair", store_rope=1).plan,
                         ["gather_materials", *RAFT_PLAN])

    def test_01_without_rope_becomes_impossible(self):
        self.assertIsNone(run("01_working_bridge", rope=0).plan)

    def test_03_with_one_rope_becomes_impossible(self):
        self.assertIsNone(run("03_new_raft", rope=1).plan)

    def test_04_with_two_wood_becomes_solvable_by_repair(self):
        self.assertEqual(run("04_insufficient_rope", wood=2).plan, REPAIR_PLAN)

    def test_05_with_one_store_wood_becomes_impossible(self):
        self.assertIsNone(run("05_camp_store", store_wood=1).plan)

    def test_07_with_raft_on_island_becomes_impossible(self):
        self.assertIsNone(run("07_existing_raft", raft_location="island").plan)

