"""Tests for the task hierarchy: method conditions only, no search."""
import unittest

from htn_starter import domain as d
from htn_starter.world import State


def applicable(task: str, state: State) -> list[str]:
    """Names of the methods for `task` whose requirements hold in `state`."""
    return [d.method_name(m) for m in d.METHODS[task] if m(state) is not None]


class DomainStructureTests(unittest.TestCase):
    def test_registry_is_consistent(self):
        d.check_domain()

    def test_compound_and_primitive_names_do_not_overlap(self):
        for task in d.METHODS:
            self.assertTrue(d.is_compound(task))
            self.assertFalse(d.is_primitive(task))
        self.assertTrue(d.is_primitive("collect_supplies"))
        self.assertFalse(d.is_compound("collect_supplies"))

    def test_methods_return_fresh_lists(self):
        first = d.full_trip(State())
        first.append("tampered")
        self.assertNotIn("tampered", d.full_trip(State()))

    def test_raft_is_tried_before_bridge_repair(self):
        names = [d.method_name(m) for m in d.METHODS[d.REACH_ISLAND]]
        self.assertLess(names.index("build_new_raft"), names.index("repair_and_cross_bridge"))

    def test_check_domain_reports_problems(self):
        with self.assertRaisesRegex(d.DomainError, "no methods"):
            d.check_domain({"empty_task": []})
        with self.assertRaisesRegex(d.DomainError, "primitive action"):
            d.check_domain({"cross_raft": [d.already_at_camp]})
