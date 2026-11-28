"""Planner acceptance tests.

Successful plans are always replayed with the independent validator, and
failure is always checked with `is None`, never with truthiness.
"""
import unittest

from htn_starter.validation import validate_plan

from tests.helpers import plan_with_trace, public_scenarios


class PublicScenarioTests(unittest.TestCase):
    def test_public_scenarios(self):
        cases = public_scenarios()
        self.assertEqual(len(cases), 7)
        for path, case in cases:
            with self.subTest(scenario=path.name):
                result, _ = plan_with_trace(case.state)
                if case.expected_solvable:
                    self.assertIsNotNone(result, "expected a plan")
                    final = validate_plan(case.state, result)
                    self.assertEqual(final.location, "camp")
                    self.assertTrue(final.supplies_collected)
                else:
                    self.assertIsNone(result, "expected planning to fail")


class PendingFeatureTests(unittest.TestCase):
    @unittest.skip('TODO: implement and test backtracking, with new raft tried first')
    def test_backtracking_trace(self):
        self.fail('Assert failed collection, backtracking, bridge alternative, and valid final plan')

    @unittest.skip('TODO: test planner base cases, state preservation, and failure')
    def test_planner_contract(self):
        self.fail('Test empty tasks -> [], impossible tasks -> None, and unchanged input')

    @unittest.skip('TODO: implement greedy comparison using the same method order')
    def test_greedy_comparison(self):
        self.fail('Compare greedy and HTN on the rope trap; explain different results')

    @unittest.skip('TODO: add repair_bridge_and_return without changing search')
    def test_second_mission(self):
        self.fail('Add methods and use validate_plan with a new goal predicate')
