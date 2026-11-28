"""Predicted effects of small live changes (see docs/LIVE_CHANGE.md).

Each test makes one change to a public scenario's start state or to a rule and
checks the outcome predicted in the cheat sheet.
"""
import unittest
from dataclasses import replace
from unittest import mock

from htn_starter import actions, domain
from htn_starter.actions import require
from htn_starter.greedy_planner import greedy_plan
from htn_starter.planner import plan_with_details
from htn_starter.trace import Trace
from htn_starter.validation import validate_plan

from tests.helpers import scenario

RAFT_PLAN = ["move_to_riverbank", "build_raft", "cross_raft", "collect_supplies",
             "cross_raft", "move_to_camp"]
REPAIR_PLAN = ["move_to_riverbank", "repair_bridge", "cross_bridge", "collect_supplies",
               "cross_bridge", "move_to_camp"]


def run(name: str, methods=None, **changes):
    state = replace(scenario(name).state, **changes)
    outcome = plan_with_details(state, ["retrieve_supplies"], methods=methods)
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


def _repair_needs_three_wood(s):
    require(s.location == "riverbank", "must be at riverbank")
    require(not s.bridge_usable, "bridge is already usable")
    require(s.wood >= 3, "need at least three wood")
    return replace(s, wood=s.wood - 3, bridge_usable=True)


def _raft_needs_two_wood(s):
    require(s.location == "riverbank", "must be at riverbank")
    require(s.raft_location is None, "a raft already exists")
    require(s.wood >= 2, "need at least two wood")
    require(s.rope >= 1, "need at least one rope")
    return replace(s, wood=s.wood - 2, rope=s.rope - 1, raft_location="riverbank")


def _collect_uses_up_rope(s):
    require(s.location == "island", "must be on the island")
    require(s.rope >= 1, "need at least one rope to collect supplies")
    require(not s.supplies_collected, "supplies already collected")
    return replace(s, rope=s.rope - 1, supplies_collected=True)


class RuleChangeTests(unittest.TestCase):
    def test_repair_costing_three_wood_breaks_02(self):
        # Only the action changes; the method still says 2 wood. The method is
        # tried, the simulated action rejects it, and the planner reports None.
        with mock.patch.dict(actions.ACTIONS, {"repair_bridge": _repair_needs_three_wood}):
            outcome = run("02_bridge_repair")
            self.assertIsNone(outcome.plan)
            trace = Trace()
            plan_with_details(scenario("02_bridge_repair").state, ["retrieve_supplies"], trace)
            self.assertTrue(any("need at least three wood" in line for line in trace.lines))
            self.assertEqual(run("02_bridge_repair", wood=3).plan, REPAIR_PLAN)

    def test_raft_costing_two_wood_breaks_03_but_not_02(self):
        with mock.patch.dict(actions.ACTIONS, {"build_raft": _raft_needs_two_wood}):
            self.assertIsNone(run("03_new_raft").plan)
            self.assertEqual(run("02_bridge_repair").plan, REPAIR_PLAN)

    def test_collect_consuming_rope_changes_nothing_in_public_cases(self):
        with mock.patch.dict(actions.ACTIONS, {"collect_supplies": _collect_uses_up_rope}):
            for name in ("01_working_bridge", "02_bridge_repair", "03_new_raft",
                         "07_existing_raft"):
                with self.subTest(scenario=name):
                    self.assertIsNotNone(run(name).plan)

    def test_swapping_method_order_removes_the_backtrack(self):
        options = list(domain.METHODS[domain.REACH_ISLAND])
        a = options.index(domain.build_new_raft)
        b = options.index(domain.repair_and_cross_bridge)
        options[a], options[b] = options[b], options[a]
        swapped = {**domain.METHODS, domain.REACH_ISLAND: options}
        outcome = run("02_bridge_repair", methods=swapped)
        self.assertEqual(outcome.plan, REPAIR_PLAN)
        self.assertEqual(outcome.stats.backtracks, 0)
        # Greedy now succeeds too, which is why the brief fixes the raft-first order.
        self.assertIsNotNone(greedy_plan(scenario("02_bridge_repair").state,
                                         ["retrieve_supplies"], Trace(), methods=swapped))
        self.assertEqual(run("03_new_raft", methods=swapped).plan, RAFT_PLAN)
