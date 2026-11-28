import json
import unittest

from htn_starter.event_recorder import record_planning_run, state_from_dict, state_to_dict
from htn_starter.missions import BRIDGE
from htn_starter.world import State

from tests.helpers import scenario


class EventRecorderTests(unittest.TestCase):
    def test_run_is_json_ready(self):
        run = record_planning_run(scenario("02_bridge_repair").state)
        text = json.dumps(run)
        self.assertIn("build_new_raft", text)
        self.assertEqual(run["result"]["status"], "success")
        self.assertTrue(run["result"]["goal_met"])
        self.assertEqual(run["events"][0]["index"], 0)
        self.assertEqual(run["result"]["stats"]["backtracks"], 2)

    def test_greedy_and_failure_runs(self):
        run = record_planning_run(scenario("02_bridge_repair").state, greedy=True)
        self.assertEqual(run["planner"], "greedy")
        self.assertEqual(run["result"]["status"], "failure")
        self.assertIsNone(run["result"]["plan"])

    def test_second_mission(self):
        run = record_planning_run(State(store_wood=2), BRIDGE)
        self.assertEqual(run["mission"], "repair_bridge_and_return")
        self.assertTrue(run["result"]["goal_met"])

    def test_state_round_trip_and_validation(self):
        state = State(location="island", rope=2, raft_location="island")
        self.assertEqual(state_from_dict(state_to_dict(state)), state)
        with self.assertRaises(ValueError):
            state_from_dict({"gold": 3})
        with self.assertRaises(ValueError):
            state_from_dict({"wood": -1})
        with self.assertRaises(ValueError):
            state_from_dict(["not", "a", "dict"])
