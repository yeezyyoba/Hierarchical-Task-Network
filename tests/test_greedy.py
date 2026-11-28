"""Greedy baseline: same method order as HTN, but no revisiting of choices."""
import unittest

from htn_starter.greedy import greedy_plan
from htn_starter.planner import plan
from htn_starter.trace import Trace
from htn_starter.validation import validate_plan

from tests.helpers import public_scenarios, scenario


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

