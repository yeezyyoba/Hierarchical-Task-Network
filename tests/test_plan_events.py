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
