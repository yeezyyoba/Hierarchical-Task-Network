"""Tests for the task hierarchy: method conditions only, no search."""
import unittest

from htn_starter import domain as d
from htn_starter.world import State


def applicable(task: str, state: State) -> list[str]:
    """Names of the methods for `task` whose requirements hold in `state`."""
    return [d.method_name(m) for m in d.METHODS[task] if m(state) is not None]


class DomainStructureTests(unittest.TestCase):
    def test_registry_is_consistent(self):
        d.check_methods_are_valid()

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

    def test_check_methods_are_valid_reports_problems(self):
        with self.assertRaisesRegex(d.DomainError, "no methods"):
            d.check_methods_are_valid({"empty_task": []})
        with self.assertRaisesRegex(d.DomainError, "primitive action"):
            d.check_methods_are_valid({"cross_raft": [d.already_at_camp]})


class MethodConditionTests(unittest.TestCase):
    def test_retrieve_supplies_options(self):
        self.assertEqual(applicable(d.RETRIEVE_SUPPLIES, State()), ["full_trip"])
        self.assertEqual(applicable(d.RETRIEVE_SUPPLIES, State(supplies_collected=True)),
                         ["mission_complete"])
        self.assertEqual(applicable(d.RETRIEVE_SUPPLIES,
                                    State(location="island", supplies_collected=True)),
                         ["return_with_supplies"])

    def test_empty_list_means_applicable_with_no_work(self):
        self.assertEqual(d.mission_complete(State(supplies_collected=True)), [])
        self.assertIsNone(d.mission_complete(State()))

    def test_prepare_resources_options(self):
        self.assertEqual(applicable(d.PREPARE_RESOURCES, State(store_wood=2)),
                         ["gather_at_camp", "skip_preparation"])
        self.assertEqual(applicable(d.PREPARE_RESOURCES, State()), ["skip_preparation"])
        self.assertEqual(applicable(d.PREPARE_RESOURCES,
                                    State(location="riverbank", store_rope=1)),
                         ["walk_back_and_gather", "skip_preparation"])

    def test_reach_island_rope_trap_offers_both_strategies(self):
        # Scenario 02: both strategies pass their own conditions.
        state = State(wood=2, rope=1)
        self.assertEqual(applicable(d.REACH_ISLAND, state),
                         ["build_new_raft", "repair_and_cross_bridge"])

    def test_reach_island_other_cases(self):
        self.assertEqual(applicable(d.REACH_ISLAND, State(location="island")),
                         ["already_on_island"])
        self.assertEqual(applicable(d.REACH_ISLAND, State(bridge_usable=True, rope=1)),
                         ["cross_usable_bridge"])
        self.assertEqual(applicable(d.REACH_ISLAND, State(raft_location="riverbank")),
                         ["use_existing_raft"])
        self.assertEqual(applicable(d.REACH_ISLAND, State(raft_location="island", wood=1,
                                                          rope=1)), [])

    def test_return_to_camp_options(self):
        self.assertEqual(applicable(d.RETURN_TO_CAMP, State()), ["already_at_camp"])
        self.assertEqual(applicable(d.RETURN_TO_CAMP, State(location="riverbank")),
                         ["walk_from_riverbank"])
        both = State(location="island", bridge_usable=True, raft_location="island")
        self.assertEqual(applicable(d.RETURN_TO_CAMP, both),
                         ["cross_back_by_bridge", "cross_back_by_raft"])

    def test_blocker_reasons_are_specific(self):
        self.assertEqual(d.why_method_not_applicable(d.repair_and_cross_bridge, State(wood=1)),
                         "need at least 2 wood")
        self.assertEqual(d.why_method_not_applicable(d.use_existing_raft, State()),
                         "no raft at riverbank")
        self.assertEqual(d.why_method_not_applicable(d.cross_usable_bridge, State()),
                         "bridge is broken")


class TaskHierarchyTests(unittest.TestCase):
    def test_supplies_hierarchy_order_and_methods(self):
        tree = d.task_hierarchy(d.RETRIEVE_SUPPLIES)
        self.assertEqual([t["task"] for t in tree],
                         ["retrieve_supplies", "prepare_resources", "reach_island",
                          "return_to_camp", "go_to_riverbank"])
        reach = next(t for t in tree if t["task"] == "reach_island")
        self.assertEqual([m["name"] for m in reach["methods"]][3:],
                         ["build_new_raft", "repair_and_cross_bridge"])

    def test_bridge_hierarchy_reuses_shared_tasks(self):
        tasks = [t["task"] for t in d.task_hierarchy(d.REPAIR_BRIDGE_AND_RETURN)]
        self.assertIn("ensure_bridge_usable", tasks)
        self.assertNotIn("reach_island", tasks)
