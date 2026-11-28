"""The structured event listener used by the viewer."""
import unittest

from htn_starter.planner import SearchLimits, plan_with_details
from htn_starter.trace import Trace

from tests.helpers import public_scenarios, scenario

KINDS = {"expand", "method_rejected", "method_chosen", "action_ok", "action_failed",
         "backtrack", "task_failed", "cycle", "result"}


def events_for(state, **kwargs):
    events, trace = [], Trace()
    outcome = plan_with_details(state, ["retrieve_supplies"], trace,
                                on_event=events.append, **kwargs)
    return events, trace, outcome


class ListenerTests(unittest.TestCase):
    def test_listening_does_not_change_any_result(self):
        for _, case in public_scenarios():
            with self.subTest(scenario=case.name):
                _, _, heard = events_for(case.state)
                quiet = plan_with_details(case.state, ["retrieve_supplies"])
                self.assertEqual(heard.plan, quiet.plan)
                self.assertEqual(heard.stats, quiet.stats)

    def test_one_event_per_trace_line(self):
        for _, case in public_scenarios():
            with self.subTest(scenario=case.name):
                events, trace, _ = events_for(case.state)
                self.assertEqual(len(events), len(trace.lines))
                self.assertLessEqual({e.kind for e in events}, KINDS)

    def test_last_event_is_the_result(self):
        events, _, outcome = events_for(scenario("02_bridge_repair").state)
        self.assertEqual(events[-1].kind, "result")
        self.assertEqual(events[-1].detail, "success")
        self.assertEqual(list(events[-1].plan), outcome.plan)
        failed, _, _ = events_for(scenario("04_insufficient_rope").state)
        self.assertEqual(failed[-1].detail, "failure")
        self.assertIsNone(failed[-1].plan)

    def test_limit_result_event(self):
        events, _, _ = events_for(scenario("02_bridge_repair").state,
                                  limits=SearchLimits(max_expansions=3))
        self.assertEqual(events[-1].kind, "result")
        self.assertEqual(events[-1].detail, "limit_reached")


class RopeTrapEventTests(unittest.TestCase):
    def setUp(self):
        self.events, _, _ = events_for(scenario("02_bridge_repair").state)

    def find(self, kind, **match):
        for i, e in enumerate(self.events):
            if e.kind == kind and all(getattr(e, k) == v for k, v in match.items()):
                return i
        return -1

    def test_events_tell_the_backtracking_story_in_order(self):
        raft = self.find("method_chosen", task="reach_island", method="build_new_raft")
        built = self.find("action_ok", task="build_raft")
        failed = self.find("action_failed", task="collect_supplies")
        undo = self.find("backtrack", task="reach_island", method="build_new_raft")
        repair = self.find("method_chosen", task="reach_island",
                           method="repair_and_cross_bridge")
        self.assertTrue(0 <= raft < built < failed < undo < repair)

    def test_states_show_the_rope_spent_and_restored(self):
        built = self.events[self.find("action_ok", task="build_raft")]
        self.assertEqual((built.state.wood, built.state.rope), (1, 0))
        self.assertEqual(built.state.raft_location, "riverbank")
        undo = self.events[self.find("backtrack", task="reach_island")]
        self.assertEqual((undo.state.wood, undo.state.rope), (2, 1))
        self.assertIsNone(undo.state.raft_location)

    def test_failure_reason_and_subtasks_are_reported(self):
        failed = self.events[self.find("action_failed", task="collect_supplies")]
        self.assertIn("rope", failed.detail)
        chosen = self.events[self.find("method_chosen", method="build_new_raft")]
        self.assertEqual(chosen.subtasks, ("go_to_riverbank", "build_raft", "cross_raft"))
        rejected = self.events[self.find("method_rejected", method="cross_usable_bridge")]
        self.assertEqual(rejected.detail, "bridge is broken")

    def test_greedy_backtrack_event_says_no_retry(self):
        events, _, _ = events_for(scenario("02_bridge_repair").state, greedy=True)
        self.assertTrue(any(e.kind == "backtrack" and "greedy" in e.detail for e in events))
        self.assertFalse(any(e.kind == "method_chosen" and e.method == "repair_and_cross_bridge"
                             for e in events))
