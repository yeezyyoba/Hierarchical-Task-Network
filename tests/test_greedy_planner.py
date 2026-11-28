"""Greedy baseline: same method order as HTN, but no revisiting of choices."""
import unittest

from htn_starter.greedy_planner import greedy_plan, greedy_plan_with_details
from htn_starter.planner import plan
from htn_starter.trace import Trace
from htn_starter.validation import validate_plan

from tests.helpers import first_index, public_scenarios, scenario


class GreedyAgreementTests(unittest.TestCase):
    def test_greedy_matches_htn_when_the_first_choice_works(self):
        for stem in ("01_working_bridge", "03_new_raft", "07_existing_raft"):
            with self.subTest(scenario=stem):
                state = scenario(stem).state
                greedy = greedy_plan(state, ["retrieve_supplies"], Trace())
                self.assertEqual(greedy, plan(state, ["retrieve_supplies"], Trace()))
                validate_plan(state, greedy)

    def test_greedy_also_fails_on_impossible_scenarios(self):
        for stem in ("04_insufficient_rope", "06_no_rope"):
            with self.subTest(scenario=stem):
                self.assertIsNone(greedy_plan(scenario(stem).state, ["retrieve_supplies"],
                                              Trace()))

    def test_greedy_never_returns_an_invalid_plan(self):
        for _, case in public_scenarios():
            result = greedy_plan(case.state, ["retrieve_supplies"], Trace())
            if result is not None:
                validate_plan(case.state, result)


class GreedyRopeTrapTests(unittest.TestCase):
    def test_greedy_fails_where_htn_backtracks(self):
        for stem in ("02_bridge_repair", "05_camp_store"):
            with self.subTest(scenario=stem):
                state = scenario(stem).state
                self.assertIsNone(greedy_plan(state, ["retrieve_supplies"], Trace()))
                self.assertIsNotNone(plan(state, ["retrieve_supplies"], Trace()))

    def test_greedy_trace_shows_it_did_not_try_bridge_repair(self):
        trace = Trace()
        greedy_plan(scenario("02_bridge_repair").state, ["retrieve_supplies"], trace)
        lines = trace.lines
        self.assertNotEqual(first_index(lines, "[method]", "reach_island.build_new_raft"), -1)
        self.assertNotEqual(first_index(lines, "collect_supplies", "rope"), -1)
        self.assertNotEqual(first_index(lines, "greedy search does not revisit"), -1)
        self.assertEqual(first_index(lines, "[method]", "repair_and_cross_bridge"), -1)
        self.assertIn("greedy choices led to a dead end", lines[-1])

    def test_greedy_explores_less_but_misses_the_plan(self):
        state = scenario("02_bridge_repair").state
        greedy = greedy_plan_with_details(state, ["retrieve_supplies"])
        self.assertIsNone(greedy.plan)
        self.assertEqual(greedy.stats.actions_simulated, 3)
