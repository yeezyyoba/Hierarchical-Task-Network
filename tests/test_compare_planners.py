import unittest

from htn_starter.compare_planners import (
    compare_htn_and_greedy,
    comparison_table,
    describe_outcome,
)

from tests.helpers import public_scenarios, scenario


class ComparisonTests(unittest.TestCase):
    def test_only_the_rope_trap_scenarios_differ(self):
        differ = [c.name for c in (compare_htn_and_greedy(case) for _, case in public_scenarios())
                  if not c.same_result]
        self.assertEqual(differ, ["02_bridge_repair", "05_camp_store"])

    def test_describe_outcomes(self):
        c = compare_htn_and_greedy(scenario("02_bridge_repair"))
        self.assertEqual(describe_outcome(c.htn), "plan (6 actions)")
        self.assertEqual(describe_outcome(c.greedy), "None")

    def test_tables(self):
        rows = [compare_htn_and_greedy(case) for _, case in public_scenarios()]
        text = comparison_table(rows)
        self.assertEqual(text.count(" NO"), 2)
        markdown = comparison_table(rows, markdown=True)
        self.assertIn("| 02_bridge_repair | solvable | plan (6 actions) | None | 2 | NO |",
                      markdown)
