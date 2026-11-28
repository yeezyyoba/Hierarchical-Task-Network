import unittest

from htn_starter.results_table import markdown_table, make_result_row, summary_line, text_table
from htn_starter.runner import run_scenario

from tests.helpers import public_scenarios


class ResultTableTests(unittest.TestCase):
    def setUp(self):
        self.rows = [make_result_row(run_scenario(case)) for _, case in public_scenarios()]

    def test_one_row_per_scenario_and_all_pass(self):
        self.assertEqual(len(self.rows), 7)
        self.assertTrue(all(r.verdict == "PASS" for r in self.rows))
        self.assertEqual(summary_line(self.rows), "7/7 scenarios behaved as expected")

    def test_rows_describe_the_outcome(self):
        by_name = {r.name: r for r in self.rows}
        self.assertEqual(by_name["02_bridge_repair"].outcome, "plan found")
        self.assertEqual(by_name["02_bridge_repair"].actions, "6")
        self.assertGreater(by_name["02_bridge_repair"].backtracks, 0)
        self.assertEqual(by_name["04_insufficient_rope"].outcome, "no plan (None)")
        self.assertEqual(by_name["04_insufficient_rope"].actions, "-")

    def test_table_formats(self):
        text = text_table(self.rows)
        self.assertEqual(len(text.splitlines()), 9)
        markdown = markdown_table(self.rows)
        self.assertTrue(markdown.startswith("| Scenario | Expected |"))
        self.assertEqual(markdown.count("\n"), 8)
