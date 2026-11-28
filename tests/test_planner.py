"""Planner acceptance tests.

Successful plans are always replayed with the independent validator, and
failure is always checked with `is None`, never with truthiness.
"""
import unittest
from dataclasses import asdict

from htn_starter.greedy_planner import greedy_plan
from htn_starter.planner import (
    SearchLimitReached,
    SearchLimits,
    Status,
    UnknownTaskError,
    plan,
    plan_with_details,
)
from htn_starter.trace import Trace
from htn_starter.validation import PlanValidationError, validate_plan
from htn_starter.world import State

from tests.helpers import first_index, plan_with_trace, public_scenarios, scenario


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


class ExpectedPlanTests(unittest.TestCase):
    """The exact plans document which method the planner chose for each case."""

    EXPECTED = {
        "01_working_bridge": ["move_to_riverbank", "cross_bridge", "collect_supplies",
                              "cross_bridge", "move_to_camp"],
        "02_bridge_repair": ["move_to_riverbank", "repair_bridge", "cross_bridge",
                             "collect_supplies", "cross_bridge", "move_to_camp"],
        "03_new_raft": ["move_to_riverbank", "build_raft", "cross_raft", "collect_supplies",
                        "cross_raft", "move_to_camp"],
        "05_camp_store": ["gather_materials", "move_to_riverbank", "repair_bridge",
                          "cross_bridge", "collect_supplies", "cross_bridge", "move_to_camp"],
        "07_existing_raft": ["move_to_riverbank", "cross_raft", "collect_supplies",
                             "cross_raft", "move_to_camp"],
    }

    def test_exact_plans(self):
        for path, case in public_scenarios():
            if path.stem not in self.EXPECTED:
                continue
            with self.subTest(scenario=path.stem):
                result, _ = plan_with_trace(case.state)
                self.assertEqual(result, self.EXPECTED[path.stem])

    def test_alternative_methods_are_chosen_from_the_state(self):
        chosen = {
            "01_working_bridge": "reach_island.cross_usable_bridge",
            "02_bridge_repair": "reach_island.repair_and_cross_bridge",
            "03_new_raft": "reach_island.build_new_raft",
            "07_existing_raft": "reach_island.use_existing_raft",
        }
        for stem, method in chosen.items():
            with self.subTest(scenario=stem):
                _, lines = plan_with_trace(scenario(stem).state)
                successful = [line for line in lines if "[method] reach_island." in line]
                self.assertIn(method, successful[-1])


class BacktrackingTests(unittest.TestCase):
    """Scenario 02: build_new_raft is tried first, is legal, and spends the only rope."""

    def setUp(self):
        self.state = scenario("02_bridge_repair").state
        self.result, self.lines = plan_with_trace(self.state)

    def test_backtracking_trace(self):
        raft = first_index(self.lines, "[method]", "reach_island.build_new_raft")
        collect_fail = first_index(self.lines, "[condition_failed]", "collect_supplies", "rope")
        undo = first_index(self.lines, "[backtrack]", "reach_island.build_new_raft")
        repair = first_index(self.lines, "[method]", "reach_island.repair_and_cross_bridge")
        self.assertTrue(0 <= raft < collect_fail < undo < repair, self.lines)
        self.assertIn("repair_bridge", self.result)
        validate_plan(self.state, self.result)

    def test_raft_branch_really_ran_before_failing(self):
        # The failure is not caught by method conditions: build_raft and
        # cross_raft were simulated successfully before collection failed.
        raft = first_index(self.lines, "[method]", "reach_island.build_new_raft")
        collect_fail = first_index(self.lines, "[condition_failed]", "collect_supplies")
        between = self.lines[raft:collect_fail]
        self.assertTrue(any("action build_raft -> ok" in line for line in between))
        self.assertTrue(any("action cross_raft -> ok" in line for line in between))

    def test_backtrack_restores_the_rope(self):
        undo = self.lines[first_index(self.lines, "[backtrack]", "reach_island.build_new_raft")]
        self.assertIn("2 wood, 1 rope", undo)
        self.assertIn("raft none", undo)

    def test_failed_branch_leaves_no_actions_in_the_plan(self):
        self.assertNotIn("build_raft", self.result)
        self.assertNotIn("cross_raft", self.result)
        self.assertEqual(self.result.count("move_to_riverbank"), 1)


class LaterFailureTests(unittest.TestCase):
    def test_failure_in_return_to_camp_rejects_the_whole_plan(self):
        # On the island with the supplies but no bridge and no raft here:
        # nothing can bring the character home, so no partial plan is returned.
        stranded = State(location="island", rope=1, supplies_collected=True,
                         raft_location="riverbank")
        result, lines = plan_with_trace(stranded)
        self.assertIsNone(result)
        self.assertNotEqual(first_index(lines, "return_to_camp: no remaining method"), -1)

    def test_every_strategy_is_tried_before_reporting_failure(self):
        _, lines = plan_with_trace(scenario("04_insufficient_rope").state)
        self.assertNotEqual(first_index(lines, "[backtrack]", "build_new_raft"), -1)
        self.assertNotEqual(first_index(lines, "repair_and_cross_bridge: need at least 2 wood"),
                            -1)
        self.assertIn("FAILED", lines[-1])


class PlannerContractTests(unittest.TestCase):
    def test_empty_task_list_is_an_empty_successful_plan(self):
        result, lines = plan_with_trace(State(), tasks=())
        self.assertEqual(result, [])
        self.assertIsNotNone(result)
        self.assertIn("empty plan", lines[-1])

    def test_impossible_tasks_return_none(self):
        result, _ = plan_with_trace(scenario("06_no_rope").state)
        self.assertIsNone(result)
        result, _ = plan_with_trace(State(), tasks=("cross_bridge",))
        self.assertIsNone(result)

    def test_empty_plan_is_not_the_same_as_reaching_the_goal(self):
        # An empty task list succeeds, but it does not complete the mission.
        result, _ = plan_with_trace(State(), tasks=())
        with self.assertRaises(PlanValidationError):
            validate_plan(State(), result)

    def test_completed_mission_needs_no_actions(self):
        done = State(supplies_collected=True)
        result, lines = plan_with_trace(done)
        self.assertEqual(result, [])
        self.assertEqual(validate_plan(done, result), done)
        self.assertNotEqual(first_index(lines, "retrieve_supplies.mission_complete"), -1)


class InputPreservationTests(unittest.TestCase):
    def test_start_state_is_unchanged(self):
        for _, case in public_scenarios():
            before = asdict(case.state)
            plan_with_trace(case.state)
            self.assertEqual(asdict(case.state), before)

    def test_task_list_is_not_mutated(self):
        tasks = ["retrieve_supplies"]
        plan(scenario("02_bridge_repair").state, tasks, Trace())
        self.assertEqual(tasks, ["retrieve_supplies"])

    def test_planning_twice_gives_the_same_answer(self):
        state = scenario("05_camp_store").state
        self.assertEqual(plan_with_trace(state)[0], plan_with_trace(state)[0])

    def test_failed_branches_do_not_leak_into_the_final_state(self):
        outcome = plan_with_details(scenario("02_bridge_repair").state, ["retrieve_supplies"])
        self.assertEqual(outcome.final_state.rope, 1)
        self.assertIsNone(outcome.final_state.raft_location)
        self.assertEqual(outcome.final_state,
                         validate_plan(scenario("02_bridge_repair").state, outcome.plan))


class InputErrorTests(unittest.TestCase):
    def test_unknown_top_level_task_raises(self):
        with self.assertRaisesRegex(UnknownTaskError, "fly_to_island"):
            plan(State(), ["fly_to_island"], Trace())

    def test_unknown_subtask_from_a_method_raises(self):
        broken = {"mission": [lambda s: ["move_to_riverbank", "teleport"]]}
        with self.assertRaisesRegex(UnknownTaskError, "teleport"):
            plan(State(), ["mission"], Trace(), methods=broken)

    def test_unknown_task_is_not_reported_as_failure(self):
        # A typo must not look like "no plan exists".
        with self.assertRaises(UnknownTaskError):
            plan(State(), ["retrieve_suplies"], Trace())

    def test_bad_argument_types_raise_type_error(self):
        for state, tasks in [(State(), "retrieve_supplies"), (State(), [1]),
                             ({"location": "camp"}, ["retrieve_supplies"])]:
            with self.subTest(state=state, tasks=tasks), self.assertRaises(TypeError):
                plan(state, tasks, Trace())


class PrimitiveTaskTests(unittest.TestCase):
    def test_a_list_of_actions_plans_to_itself_when_legal(self):
        tasks = ["move_to_riverbank", "repair_bridge", "cross_bridge"]
        result, _ = plan_with_trace(State(wood=2), tasks=tasks)
        self.assertEqual(result, tasks)

    def test_an_illegal_action_in_the_list_fails(self):
        result, lines = plan_with_trace(State(wood=1), tasks=["move_to_riverbank",
                                                              "repair_bridge"])
        self.assertIsNone(result)
        self.assertNotEqual(first_index(lines, "repair_bridge", "two wood"), -1)

    def test_compound_and_primitive_tasks_can_be_mixed(self):
        result, _ = plan_with_trace(State(store_rope=1, bridge_usable=True),
                                    tasks=["gather_materials", "reach_island"])
        self.assertEqual(result, ["gather_materials", "move_to_riverbank", "cross_bridge"])


def chain_domain(length: int) -> dict:
    """t0 -> t1 -> ... -> t<length>, which needs no actions: depth grows each step."""
    methods = {f"t{i}": [(lambda nxt: lambda s: [nxt])(f"t{i + 1}")] for i in range(length)}
    methods[f"t{length}"] = [lambda s: []]
    return methods


def exploding_domain(levels: int) -> dict:
    """Two methods per level, both leading down; the bottom never applies."""
    methods = {f"x{i}": [(lambda nxt: lambda s: [nxt])(f"x{i + 1}")] * 2 for i in range(levels)}
    methods[f"x{levels}"] = [lambda s: None]
    return methods


class CycleTests(unittest.TestCase):
    def test_self_recursive_method_is_cut_off_as_failure(self):
        loop = {"loop": [lambda s: ["loop"]]}
        outcome = plan_with_details(State(), ["loop"], methods=loop)
        self.assertIs(outcome.status, Status.FAILURE)
        self.assertEqual(outcome.stats.cycles_blocked, 1)

    def test_cycle_does_not_block_a_working_alternative(self):
        domain = {"go": [lambda s: ["go"], lambda s: ["move_to_riverbank"]]}
        result, lines = plan_with_trace(State(), tasks=["go"], methods=domain)
        self.assertEqual(result, ["move_to_riverbank"])
        self.assertNotEqual(first_index(lines, "cycle detected"), -1)

    def test_mutual_recursion_is_detected(self):
        domain = {"ping": [lambda s: ["pong"]], "pong": [lambda s: ["ping"]]}
        self.assertIsNone(plan_with_trace(State(), tasks=["ping"], methods=domain)[0])


class SearchLimitTests(unittest.TestCase):
    def test_depth_limit_raises_from_plan(self):
        with self.assertRaises(SearchLimitReached) as caught:
            plan(State(), ["t0"], Trace(), methods=chain_domain(60),
                 limits=SearchLimits(max_depth=10))
        self.assertEqual(caught.exception.limit, "max_depth")
        self.assertEqual(caught.exception.value, 10)

    def test_shallow_enough_chain_succeeds(self):
        result = plan(State(), ["t0"], Trace(), methods=chain_domain(8),
                      limits=SearchLimits(max_depth=10))
        self.assertEqual(result, [])

    def test_expansion_budget_raises_from_plan(self):
        with self.assertRaises(SearchLimitReached) as caught:
            plan(State(), ["x0"], Trace(), methods=exploding_domain(20),
                 limits=SearchLimits(max_expansions=500))
        self.assertEqual(caught.exception.limit, "max_expansions")
        self.assertEqual(caught.exception.stats.expansions, 501)

    def test_limit_is_reported_separately_from_failure(self):
        small = plan_with_details(State(), ["x0"], methods=exploding_domain(4))
        big = plan_with_details(State(), ["x0"], methods=exploding_domain(20),
                            limits=SearchLimits(max_expansions=500))
        self.assertIs(small.status, Status.FAILURE)
        self.assertIs(big.status, Status.LIMIT_REACHED)
        self.assertIsNone(big.plan)
        self.assertIn("max_expansions", big.reason)

    def test_limit_trace_says_it_is_not_a_proof(self):
        trace = Trace()
        plan_with_details(State(), ["t0"], trace, methods=chain_domain(60),
                      limits=SearchLimits(max_depth=5))
        self.assertIn("not a proof of failure", trace.lines[-1])

    def test_tight_limits_stop_a_real_scenario(self):
        with self.assertRaises(SearchLimitReached):
            plan(scenario("02_bridge_repair").state, ["retrieve_supplies"], Trace(),
                 limits=SearchLimits(max_expansions=3))

    def test_default_limits_are_ample_for_public_scenarios(self):
        for _, case in public_scenarios():
            outcome = plan_with_details(case.state, ["retrieve_supplies"])
            self.assertIsNot(outcome.status, Status.LIMIT_REACHED)
            self.assertLess(outcome.stats.expansions, 100)

    def test_invalid_limits_are_rejected(self):
        for bad in ({"max_depth": 0}, {"max_expansions": -1}, {"max_depth": 2.5}):
            with self.subTest(limits=bad), self.assertRaises(ValueError):
                SearchLimits(**bad)


class StatisticsTests(unittest.TestCase):
    def stats(self, name):
        return plan_with_details(scenario(name).state, ["retrieve_supplies"]).stats

    def test_direct_success_needs_no_backtracking(self):
        for name in ("01_working_bridge", "03_new_raft", "07_existing_raft"):
            with self.subTest(scenario=name):
                self.assertEqual(self.stats(name).backtracks, 0)

    def test_rope_trap_backtracks(self):
        stats = self.stats("02_bridge_repair")
        self.assertGreaterEqual(stats.backtracks, 1)
        self.assertEqual(stats.actions_rejected, 1)  # the failed collect_supplies

    def test_impossible_cases_back_out_of_every_open_choice(self):
        # go_to_riverbank, reach_island, prepare_resources and retrieve_supplies
        # each had a method in progress, and each one is abandoned in turn.
        for name in ("04_insufficient_rope", "06_no_rope"):
            with self.subTest(scenario=name):
                self.assertEqual(self.stats(name).backtracks, 4)


class TraceFormatTests(unittest.TestCase):
    def test_trace_uses_only_the_documented_events(self):
        _, lines = plan_with_trace(scenario("02_bridge_repair").state)
        events = {line.strip().split("]")[0] + "]" for line in lines}
        self.assertLessEqual(events, {"[expand]", "[method]", "[condition_failed]",
                                      "[backtrack]", "[plan]"})

    def test_trace_starts_with_the_mission_and_ends_with_the_result(self):
        _, lines = plan_with_trace(scenario("01_working_bridge").state)
        self.assertEqual(lines[0], "[expand] retrieve_supplies")
        self.assertTrue(lines[-1].startswith("[plan] FOUND (5 actions)"))

    def test_indentation_follows_the_hierarchy(self):
        _, lines = plan_with_trace(scenario("01_working_bridge").state)
        top = lines[first_index(lines, "[expand] reach_island")]
        inner = lines[first_index(lines, "[expand] go_to_riverbank")]
        self.assertLess(len(top) - len(top.lstrip()), len(inner) - len(inner.lstrip()))

    def test_rejected_methods_carry_a_reason(self):
        _, lines = plan_with_trace(scenario("07_existing_raft").state)
        self.assertNotEqual(first_index(lines, "cross_usable_bridge: bridge is broken"), -1)


class GreedyComparisonTests(unittest.TestCase):
    def test_greedy_comparison(self):
        # Same method order for both: build_new_raft before repair_and_cross_bridge.
        # Greedy keeps the raft (legal locally, spends the only rope) and fails at
        # collection; HTN revisits that choice and finds bridge repair.
        state = scenario("02_bridge_repair").state
        htn, htn_lines = plan_with_trace(state)
        greedy_trace = Trace()
        greedy = greedy_plan(state, ["retrieve_supplies"], greedy_trace)
        self.assertIsNone(greedy)
        self.assertIsNotNone(htn)
        validate_plan(state, htn)
        self.assertNotEqual(first_index(greedy_trace.lines, "[method]", "build_new_raft"), -1)
        self.assertNotEqual(first_index(htn_lines, "[method]", "repair_and_cross_bridge"), -1)


class SecondMissionTests(unittest.TestCase):
    def test_second_mission(self):
        # Same plan() function, different top-level task and goal predicate.
        from htn_starter.missions import BRIDGE

        cases = {
            State(bridge_usable=True): [],
            State(store_wood=2): ["gather_materials", "move_to_riverbank", "repair_bridge",
                                  "move_to_camp"],
            State(wood=1): None,
        }
        for start, expected in cases.items():
            with self.subTest(start=start):
                result = plan(start, [BRIDGE.task], Trace())
                self.assertEqual(result, expected)
                if result is not None:
                    self.assertTrue(BRIDGE.goal(validate_plan(start, result, goal=BRIDGE.goal)))
