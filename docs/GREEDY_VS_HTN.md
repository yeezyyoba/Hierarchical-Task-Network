# HTN planner versus greedy baseline

Both planners use **the same domain, the same method order and the same
action simulation**. The greedy planner is the HTN search with one change:
once a compound task picks its first applicable method, that choice is final.
If anything later fails, greedy reports failure instead of trying the next
method. The method order was not changed to help either planner.

Run the comparison yourself:

```sh
python3 -m htn_starter.runner --compare
python3 -m htn_starter.runner scenarios/02_bridge_repair.json --greedy
python3 -m htn_starter.runner scenarios/02_bridge_repair.json
```

## Results on the public scenarios

| Scenario | Expected | HTN | Greedy | HTN backtracks | Same result |
| --- | --- | --- | --- | --- | --- |
| 01_working_bridge | solvable | plan (5 actions) | plan (5 actions) | 0 | yes |
| 02_bridge_repair | solvable | plan (6 actions) | None | 2 | NO |
| 03_new_raft | solvable | plan (6 actions) | plan (6 actions) | 0 | yes |
| 04_insufficient_rope | impossible | None | None | 4 | yes |
| 05_camp_store | solvable | plan (7 actions) | None | 2 | NO |
| 06_no_rope | impossible | None | None | 4 | yes |
| 07_existing_raft | solvable | plan (5 actions) | plan (5 actions) | 0 | yes |

When the first applicable method also works out (01, 03, 07), the planners
agree exactly. When nothing works (04, 06), both return `None`. They differ
only where an early choice is legal but ruins a later step.

## The case where they differ: scenario 02

Start: at camp, bridge broken, no raft, **2 wood, 1 rope**.

`reach_island` has two methods that pass their own conditions:

| Method (in order) | Conditions | Cost | Rope left |
| --- | --- | --- | --- |
| `build_new_raft` | no raft, 1 wood, 1 rope | 1 wood + 1 rope | 0 |
| `repair_and_cross_bridge` | bridge broken, 2 wood | 2 wood | 1 |

`collect_supplies` needs one rope (and keeps it).

**Greedy:** takes `build_new_raft` because it is first and legal. Building
and crossing both succeed, so the choice looks fine locally. On the island,
`collect_supplies` fails: no rope. Greedy does not revisit the choice and
returns `None`, even though a plan exists.

```
[method] reach_island.build_new_raft -> [go_to_riverbank, build_raft, cross_raft]
[expand] action build_raft -> ok
[expand] action cross_raft -> ok
[condition_failed] action collect_supplies: need at least one rope to collect supplies
[backtrack] ... greedy search does not revisit earlier choices
[plan] FAILED: the greedy choices led to a dead end; returning None
```

**HTN:** makes the same first choice and hits the same failure, but the
failure returns to the `reach_island` choice point. The planner restores the
state from before the raft branch (2 wood, 1 rope, no raft) and tries
`repair_and_cross_bridge`, which keeps the rope.

```
[backtrack] reach_island.build_new_raft led to a failure (here or in a later task);
            undoing its actions, back to: at camp, 2 wood, 1 rope, bridge broken, raft none
[method] reach_island.repair_and_cross_bridge -> [go_to_riverbank, repair_bridge, cross_bridge]
[expand] action collect_supplies -> ok
[plan] FOUND (6 actions): [move_to_riverbank, repair_bridge, cross_bridge,
                           collect_supplies, cross_bridge, move_to_camp]
```

Scenario 05 is the same trap reached differently: the 2 wood start in the
camp store, so both planners gather them first and then face the same choice.

## The lesson

A method's conditions only say "this is worth trying". They cannot see that
spending the rope now breaks `collect_supplies` later. Local feasibility is
not mission success, which is why the planner must be able to go back to an
earlier choice. Greedy is faster when it works (it never explores a second
branch) but it is incomplete: it can miss plans that exist.
