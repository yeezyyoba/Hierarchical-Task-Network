"""Extra scenarios in scenarios/extra/, each explained in docs/EXTRA_SCENARIOS.md.

For every scenario we pin the exact HTN result and whether greedy agrees.
"""
import unittest

from htn_starter.greedy_planner import greedy_plan
from htn_starter.planner import plan
from htn_starter.scenarios import load_scenario
from htn_starter.trace import Trace
from htn_starter.validation import validate_plan

from tests.helpers import ROOT

EXTRA_DIR = ROOT / "scenarios" / "extra"

# name -> (expected HTN plan or None, does greedy give the same result?)
EXPECTED: dict[str, tuple[list[str] | None, bool]] = {
    "x01_stranded_raft_repair": (
        [
            "move_to_riverbank", "repair_bridge", "cross_bridge", "collect_supplies",
            "cross_bridge", "move_to_camp",
        ],
        True,
    ),
    "x02_stranded_raft_short_wood": (
        None,
        True,
    ),
    "x03_store_rope_rescues": (
        [
            "gather_materials", "move_to_riverbank", "build_raft", "cross_raft",
            "collect_supplies", "cross_raft", "move_to_camp",
        ],
        True,
    ),
    "x04_store_rope_avoids_trap": (
        [
            "gather_materials", "move_to_riverbank", "build_raft", "cross_raft",
            "collect_supplies", "cross_raft", "move_to_camp",
        ],
        True,
    ),
    "x05_bridge_and_raft_both_ready": (
        [
            "move_to_riverbank", "cross_bridge", "collect_supplies", "cross_bridge",
            "move_to_camp",
        ],
        True,
    ),
    "x06_plenty_of_materials": (
        [
            "move_to_riverbank", "build_raft", "cross_raft", "collect_supplies",
            "cross_raft", "move_to_camp",
        ],
        True,
    ),
    "x07_start_at_riverbank_trap": (
        [
            "move_to_camp", "gather_materials", "move_to_riverbank", "repair_bridge",
            "cross_bridge", "collect_supplies", "cross_bridge", "move_to_camp",
        ],
        False,
    ),
    "x08_start_on_island": (
        [
            "collect_supplies", "cross_bridge", "move_to_camp",
        ],
        True,
    ),
    "x09_collected_waiting_on_island": (
        [
            "cross_raft", "move_to_camp",
        ],
        True,
    ),
    "x10_mission_already_complete": (
        [],
        True,
    ),
    "x11_no_way_back": (
        None,
        True,
    ),
    "x12_extra_wood_same_trap": (
        [
            "move_to_riverbank", "repair_bridge", "cross_bridge", "collect_supplies",
            "cross_bridge", "move_to_camp",
        ],
        False,
    ),
}


class ExtraScenarioTests(unittest.TestCase):
    def test_every_file_has_an_expectation(self):
        names = sorted(p.stem for p in EXTRA_DIR.glob("*.json"))
        self.assertEqual(names, sorted(EXPECTED))

    def test_htn_results(self):
        for name, (expected, _) in EXPECTED.items():
            case = load_scenario(EXTRA_DIR / f"{name}.json")
            with self.subTest(scenario=name):
                self.assertEqual(case.expected_solvable, expected is not None)
                result = plan(case.state, ["retrieve_supplies"], Trace())
                self.assertEqual(result, expected)
                if result is not None:
                    validate_plan(case.state, result)

    def test_greedy_agreement(self):
        for name, (expected, greedy_same) in EXPECTED.items():
            case = load_scenario(EXTRA_DIR / f"{name}.json")
            with self.subTest(scenario=name):
                greedy = greedy_plan(case.state, ["retrieve_supplies"], Trace())
                self.assertEqual(greedy == expected, greedy_same)
