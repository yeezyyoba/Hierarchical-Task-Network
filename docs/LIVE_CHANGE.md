# Live change cheat sheet

During the demo the evaluator may change one starting resource or one rule
and ask what happens. Every prediction below is checked by
`tests/test_live_changes.py`, so they are not guesses.

## How to make the change

**A starting resource:** edit the scenario's JSON file, for example
`scenarios/02_bridge_repair.json`, change one number in `"state"`, then:

```sh
python3 -m htn_starter.runner scenarios/02_bridge_repair.json --stats
```

If the change makes the case impossible, also flip `"expected_solvable"`,
otherwise the runner (correctly) reports a mismatch and exits 1. Undo with
`git checkout scenarios/`.

**A rule:** the action's preconditions and effects live in
`htn_starter/actions.py`. The matching method condition lives in
`htn_starter/domain.py`. Change both so the trace gives the clearest reason;
the planner is still correct if only the action changes (see below).

## How to reason before running it

1. Which crossing methods pass their conditions now? (`reach_island` order:
   already there, usable bridge, raft at riverbank, build raft, repair bridge.)
2. Simulate the first one in your head: what is left for `collect_supplies`
   (needs 1 rope) and for the return trip?
3. If it fails later, the planner backtracks to the next crossing method.
4. If nothing works, the answer is `None`.

Rope is usually the bottleneck: the raft spends one and collection needs one.

## Starting-resource changes

| Change | Result | Why |
| --- | --- | --- |
| 02: rope 1 → 2 | raft plan, **0 backtracks** | the raft spends one rope, one is left for collection |
| 02: wood 2 → 1 | `None` | this is scenario 04: raft leaves no rope, repair needs 2 wood |
| 02: wood 2 → 3 | repair plan, still 2 backtracks | wood was never the problem; the raft still spends the only rope |
| 02: store_rope 0 → 1 | gather, then raft plan | gathering gives 2 rope, so the first crossing works |
| 01: rope 1 → 0 | `None` | the bridge is fine but collection needs rope (scenario 06) |
| 03: rope 2 → 1 | `None` | becomes scenario 04 |
| 04: wood 1 → 2 | repair plan after backtracking | becomes scenario 02 |
| 05: store_wood 2 → 1 | `None` | after gathering it is scenario 04 |
| 07: raft riverbank → island | `None` | the raft is on the far side, no wood to repair, and a second raft is not allowed |

## Rule changes

| Change | Result | Why |
| --- | --- | --- |
| `repair_bridge` needs 3 wood (action only) | 02 → `None`; with 3 wood it works | the old method condition (2 wood) still lets the method be tried, but the simulated action rejects it, so the branch fails safely |
| `build_raft` needs 2 wood | 03 → `None`; 02 still uses repair | 03 has only 1 wood; in 02 the raft now fails its own precondition, so repair is tried directly |
| `collect_supplies` uses up the rope | all public results unchanged | nothing after collection needs rope |
| swap `build_new_raft` and `repair_and_cross_bridge` in `METHODS` | 02 → repair with **0 backtracks**, greedy also succeeds; 03 unchanged | repair is tried first and keeps the rope; 03 has only 1 wood so repair is skipped. This is why the brief fixes the raft-first order: it is what makes backtracking visible |

## What to say about a rule change that only edits the action

The planner never trusts method conditions alone: every primitive action is
simulated with the real precondition checks. A stale method condition only
means a branch gets tried and then rejected. The result stays correct; the
trace just shows the failure one step later. Updating the method condition
too makes the trace explain the reason earlier.
