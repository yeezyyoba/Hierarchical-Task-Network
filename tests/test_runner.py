"""End-to-end checks of the command-line runner and its exit codes."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path
from unittest import mock

from htn_starter import runner
from htn_starter.world import State

from tests.helpers import public_scenarios


def run_cli(*args: str) -> tuple[int, str]:
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["runner", *args]), contextlib.redirect_stdout(out):
        code = runner.main()
    return code, out.getvalue()


class RunnerTests(unittest.TestCase):
    def test_every_public_scenario_exits_zero(self):
        for path, _ in public_scenarios():
            with self.subTest(scenario=path.name):
                code, output = run_cli(str(path))
                self.assertEqual(code, 0, output)
                self.assertIn("Planning trace:", output)

    def test_success_prints_the_validated_plan(self):
        code, output = run_cli(str(public_scenarios()[1][0]))
        self.assertEqual(code, 0)
        self.assertIn("Validated plan:", output)
        self.assertIn("[backtrack]", output)

    def test_missing_file_exits_one(self):
        code, output = run_cli("does/not/exist.json")
        self.assertEqual(code, 1)
        self.assertIn("Scenario error", output)

    def test_wrong_expectation_exits_one(self):
        data = {"name": "mislabelled", "expected_solvable": True, "state": asdict(State())}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "mislabelled.json"
            path.write_text(json.dumps(data))
            code, output = run_cli(str(path))
        self.assertEqual(code, 1)
        self.assertIn("failure", output)

    def test_search_limit_exits_three(self):
        code, output = run_cli(str(public_scenarios()[1][0]), "--max-expansions", "2")
        self.assertEqual(code, 3)
        self.assertIn("not proof that no plan exists", output)

    def test_generous_limits_still_succeed(self):
        code, _ = run_cli(str(public_scenarios()[1][0]), "--max-depth", "6")
        self.assertEqual(code, 0)

    def test_invalid_limit_is_a_usage_error(self):
        with self.assertRaises(SystemExit) as caught, \
                contextlib.redirect_stderr(io.StringIO()):
            run_cli("--max-depth", "0")
        self.assertEqual(caught.exception.code, 2)

    def test_quiet_hides_the_trace(self):
        code, output = run_cli(str(public_scenarios()[0][0]), "--quiet")
        self.assertEqual(code, 0)
        self.assertNotIn("Planning trace:", output)
        self.assertIn("Validated plan:", output)

    def test_stats_reports_backtracks(self):
        _, output = run_cli(str(public_scenarios()[1][0]), "-q", "--stats")
        self.assertRegex(output, r"Search: \d+ expansions.*[1-9]\d* backtracks")

    def test_trace_out_writes_the_trace_to_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "traces" / "02.txt"
            code, _ = run_cli(str(public_scenarios()[1][0]), "-q", "--trace-out", str(target))
            text = target.read_text()
        self.assertEqual(code, 0)
        self.assertIn("Scenario: 02_bridge_repair", text)
        self.assertIn("[backtrack]", text)

    def test_all_prints_a_results_table(self):
        code, output = run_cli("--all")
        self.assertEqual(code, 0)
        self.assertIn("7/7 scenarios behaved as expected", output)
        self.assertEqual(output.count("PASS"), 7)

    def test_directory_argument_runs_every_scenario_in_it(self):
        code, output = run_cli(str(public_scenarios()[0][0].parent))
        self.assertEqual(code, 0)
        self.assertIn("04_insufficient_rope", output)

    def test_all_with_tight_limit_reports_limit_rows(self):
        code, output = run_cli("--all", "--max-expansions", "2")
        self.assertEqual(code, 3)
        self.assertIn("search limit", output)

    def test_empty_directory_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, output = run_cli(tmp)
        self.assertEqual(code, 1)
        self.assertIn("no .json scenarios", output)

    def test_markdown_table(self):
        code, output = run_cli("--all", "--markdown")
        self.assertEqual(code, 0)
        self.assertIn("| 02_bridge_repair | solvable | plan found | 6 |", output)

    def test_trace_dir_saves_one_file_per_scenario(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, _ = run_cli("--all", "--trace-dir", tmp)
            names = sorted(p.name for p in Path(tmp).iterdir())
        self.assertEqual(code, 0)
        self.assertEqual(len(names), 7)
        self.assertIn("02_bridge_repair.txt", names)

    def test_greedy_flag_fails_the_rope_trap(self):
        code, output = run_cli(str(public_scenarios()[1][0]), "--greedy")
        self.assertEqual(code, 1)
        self.assertIn("greedy baseline", output)
        self.assertIn("greedy search does not revisit", output)

    def test_greedy_all_shows_two_failures(self):
        code, output = run_cli("--all", "--greedy")
        self.assertEqual(code, 1)
        self.assertIn("5/7 scenarios behaved as expected", output)

    def test_compare_prints_both_planners(self):
        code, output = run_cli("--compare")
        self.assertEqual(code, 0)
        self.assertIn("Results differ in 2 of 7 scenarios: 02_bridge_repair, 05_camp_store",
                      output)

    def test_bridge_mission_scenarios_all_pass(self):
        directory = public_scenarios()[0][0].parent / "bridge_mission"
        code, output = run_cli(str(directory), "--mission", "repair_bridge_and_return")
        self.assertEqual(code, 0, output)
        self.assertIn("4/4 scenarios behaved as expected", output)

    def test_bridge_mission_single_run_names_the_mission(self):
        path = public_scenarios()[0][0].parent / "bridge_mission" / "b2_wood_in_store.json"
        code, output = run_cli(str(path), "--mission", "repair_bridge_and_return")
        self.assertEqual(code, 0)
        self.assertIn("Mission: repair_bridge_and_return", output)

    def test_export_events_writes_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "02.json"
            code, _ = run_cli(str(public_scenarios()[1][0]), "-q", "--export-events",
                              str(target))
            run = json.loads(target.read_text())
        self.assertEqual(code, 0)
        self.assertEqual(run["result"]["status"], "success")
        self.assertTrue(any(e["kind"] == "backtrack" for e in run["events"]))
