"""Side-by-side comparison of the HTN planner and the greedy baseline."""
from dataclasses import dataclass

from .greedy_planner import greedy_plan_with_details
from .missions import SUPPLIES, Mission
from .planner import PlanOutcome, SearchLimits, Status, plan_with_details
from .scenarios import Scenario


@dataclass(frozen=True)
class Comparison:
    name: str
    expected_solvable: bool
    htn: PlanOutcome
    greedy: PlanOutcome

    @property
    def same_result(self) -> bool:
        return self.htn.status is self.greedy.status and self.htn.plan == self.greedy.plan


def compare_htn_and_greedy(scenario: Scenario, mission: Mission = SUPPLIES, *,
                     limits: SearchLimits | None = None) -> Comparison:
    htn = plan_with_details(scenario.state, [mission.task], limits=limits)
    greedy = greedy_plan_with_details(scenario.state, [mission.task], limits=limits)
    return Comparison(scenario.name, scenario.expected_solvable, htn, greedy)


def describe_outcome(outcome: PlanOutcome) -> str:
    if outcome.status is Status.SUCCESS:
        return f"plan ({len(outcome.plan)} actions)"
    if outcome.status is Status.FAILURE:
        return "None"
    return "search limit"


HEADERS = ("Scenario", "Expected", "HTN", "Greedy", "HTN backtracks", "Same result")


def _cells(c: Comparison) -> tuple[str, ...]:
    expected = "solvable" if c.expected_solvable else "impossible"
    return (c.name, expected, describe_outcome(c.htn), describe_outcome(c.greedy),
            str(c.htn.stats.backtracks), "yes" if c.same_result else "NO")


def comparison_table(rows: list[Comparison], *, markdown: bool = False) -> str:
    cells = [HEADERS, *(_cells(c) for c in rows)]
    if markdown:
        lines = ["| " + " | ".join(line) + " |" for line in cells]
        lines.insert(1, "| " + " | ".join("---" for _ in HEADERS) + " |")
        return "\n".join(lines)
    widths = [max(len(line[i]) for line in cells) for i in range(len(HEADERS))]
    lines = ["  ".join(c.ljust(w) for c, w in zip(line, widths, strict=True)).rstrip()
             for line in cells]
    lines.insert(1, "  ".join("-" * w for w in widths))
    return "\n".join(lines)
