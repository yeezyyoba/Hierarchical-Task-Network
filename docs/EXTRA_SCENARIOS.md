# Extra scenarios

Twelve additional starting states for the supplies mission, in
`scenarios/extra/`. Each one checks a specific rule or method. The
explanation under each scenario derives its expected result from the world
rules; the planner's actual result matches and is pinned in
`tests/test_extra_scenarios.py`, so any change in behaviour fails a test.

```sh
python3 -m htn_starter.runner scenarios/extra            # results table
python3 -m htn_starter.runner --compare scenarios/extra  # HTN versus greedy
```

Every state lists only what differs from the defaults: at camp, 0 wood,
0 rope, empty store, bridge broken, no raft, supplies not collected.

## Summary

| Scenario | Expected | HTN | Greedy | HTN backtracks | Same result |
| --- | --- | --- | --- | --- | --- |
| x01_stranded_raft_repair | solvable | plan (6 actions) | plan (6 actions) | 0 | yes |
| x02_stranded_raft_short_wood | impossible | None | None | 2 | yes |
| x03_store_rope_rescues | solvable | plan (7 actions) | plan (7 actions) | 0 | yes |
| x04_store_rope_avoids_trap | solvable | plan (7 actions) | plan (7 actions) | 0 | yes |
| x05_bridge_and_raft_both_ready | solvable | plan (5 actions) | plan (5 actions) | 0 | yes |
| x06_plenty_of_materials | solvable | plan (6 actions) | plan (6 actions) | 0 | yes |
| x07_start_at_riverbank_trap | solvable | plan (8 actions) | None | 2 | NO |
| x08_start_on_island | solvable | plan (3 actions) | plan (3 actions) | 0 | yes |
| x09_collected_waiting_on_island | solvable | plan (2 actions) | plan (2 actions) | 0 | yes |
| x10_mission_already_complete | solvable | plan (0 actions) | plan (0 actions) | 0 | yes |
| x11_no_way_back | impossible | None | None | 3 | yes |
| x12_extra_wood_same_trap | solvable | plan (6 actions) | None | 2 | NO |

What they cover, by theme:

| Theme | Scenarios |
| --- | --- |
| a raft on the wrong side blocks building a new one | x01, x02 |
| materials in the camp store change the outcome | x03, x04 |
| several plans exist; method order picks one | x05, x06 |
| starting away from camp | x07, x08 |
| mission partly or fully done already | x09, x10 |
| failures discovered late | x11, x12 |

Greedy fails on two of them (x07, x12), both versions of the rope trap.

## x01_stranded_raft_repair: a raft exists, but on the wrong side

**Start:** wood=2, rope=1, raft_location=island  
**Expected:** solvable · **Plan:** move_to_riverbank, repair_bridge, cross_bridge, collect_supplies, cross_bridge, move_to_camp  
**Greedy:** same result

The raft is on the island, so `use_existing_raft` fails (no raft at the riverbank) and `build_new_raft` fails too, because the rules allow only one raft anywhere. With the new raft ruled out by its conditions, the rope trap never opens: the first applicable crossing is bridge repair, which keeps the rope. Both planners find it with no backtracking. This checks that method conditions read the whole state, not just the character's side of the river.

## x02_stranded_raft_short_wood: stranded raft and not enough wood

**Start:** wood=1, rope=1, raft_location=island  
**Expected:** impossible · **Plan:** None  
**Greedy:** same result

Same raft problem as x01, but with 1 wood the bridge cannot be repaired either (it needs 2). Every `reach_island` method fails its conditions, so the planner backs out of every open choice and returns `None`. Compare with scenario 04, which has the same materials but no raft: there a new raft can be built, and the failure only appears later at collection.

## x03_store_rope_rescues: scenario 04 plus one rope in the camp store

**Start:** wood=1, rope=1, store_rope=1  
**Expected:** solvable · **Plan:** gather_materials, move_to_riverbank, build_raft, cross_raft, collect_supplies, cross_raft, move_to_camp  
**Greedy:** same result

The inventory alone is scenario 04 (impossible). `prepare_resources.gather_at_camp` runs first and empties the store into the inventory, giving 1 wood and 2 rope. Now the raft uses one rope and the other is still there for collection. This shows why gathering is tried before skipping: extra materials never hurt.

## x04_store_rope_avoids_trap: scenario 02 plus one rope in the camp store

**Start:** wood=2, rope=1, store_rope=1  
**Expected:** solvable · **Plan:** gather_materials, move_to_riverbank, build_raft, cross_raft, collect_supplies, cross_raft, move_to_camp  
**Greedy:** same result

This is the rope trap with one extra rope waiting at camp. After gathering there are 2 wood and 2 rope, so the first crossing tried, `build_new_raft`, now works and no backtracking is needed. Greedy also succeeds. Whether a method choice is a trap depends on the whole state, not on the method itself.

## x05_bridge_and_raft_both_ready: two free crossings: method order decides

**Start:** rope=1, bridge_usable=True, raft_location=riverbank  
**Expected:** solvable · **Plan:** move_to_riverbank, cross_bridge, collect_supplies, cross_bridge, move_to_camp  
**Greedy:** same result

Both `cross_usable_bridge` and `use_existing_raft` apply and both work. The planner returns the first plan it finds, so the bridge (listed earlier) is used and the raft is left alone. A first-valid-plan search is not an optimiser; changing the method order would change the plan but not whether one exists.

## x06_plenty_of_materials: enough for any strategy

**Start:** wood=3, rope=2  
**Expected:** solvable · **Plan:** move_to_riverbank, build_raft, cross_raft, collect_supplies, cross_raft, move_to_camp  
**Greedy:** same result

With 3 wood and 2 rope, either crossing works. `build_new_raft` comes first and leaves 1 rope for collection, so the planner uses the raft without backtracking. The bridge would also have worked: the plan is valid, not necessarily the only or cheapest one.

## x07_start_at_riverbank_trap: starting at the riverbank with the wood back at camp

**Start:** location=riverbank, rope=1, store_wood=2  
**Expected:** solvable · **Plan:** move_to_camp, gather_materials, move_to_riverbank, repair_bridge, cross_bridge, collect_supplies, cross_bridge, move_to_camp  
**Greedy:** **greedy fails** (returns None)

`gather_at_camp` fails (not at camp), so `walk_back_and_gather` applies: walk to camp and gather, giving 2 wood and 1 rope. From there it is the rope trap. The raft branch fails at collection and HTN backtracks to bridge repair; greedy stays with the raft and returns `None`. The plan correctly starts by walking away from the river.

## x08_start_on_island: already on the island

**Start:** location=island, rope=1, bridge_usable=True  
**Expected:** solvable · **Plan:** collect_supplies, cross_bridge, move_to_camp  
**Greedy:** same result

`prepare_resources` has nothing to gather and `reach_island.already_on_island` needs no actions, so the plan starts straight with `collect_supplies`, then crosses back. Shows that methods with an empty list of subtasks are applicable and contribute no actions.

## x09_collected_waiting_on_island: supplies already collected, still on the island

**Start:** location=island, rope=1, supplies_collected=True, raft_location=island  
**Expected:** solvable · **Plan:** cross_raft, move_to_camp  
**Greedy:** same result

`retrieve_supplies.return_with_supplies` applies, so only `return_to_camp` is planned: the raft is on the island with the character, so `cross_back_by_raft` takes it across and the character walks to camp. Collecting again is never attempted (it would fail: supplies already collected).

## x10_mission_already_complete: nothing left to do

**Start:** supplies_collected=True  
**Expected:** solvable · **Plan:** []  
**Greedy:** same result

At camp with the supplies. `mission_complete` applies with no subtasks, so the planner returns `[]`: success with an empty plan, not `None`. The validator confirms the goal already holds. This is the case where `if not result` would wrongly report failure.

## x11_no_way_back: collection works, but the return trip cannot

**Start:** location=island, rope=1, raft_location=riverbank  
**Expected:** impossible · **Plan:** None  
**Greedy:** same result

On the island with rope, so `collect_supplies` succeeds. Then `return_to_camp` fails: the bridge is broken and the raft is on the far side. No repair or raft-building is possible from the island. The planner never returns the partial plan `[collect_supplies]`; it backs out and returns `None`. A failure in the last task rejects the whole plan.

## x12_extra_wood_same_trap: more wood does not fix a rope shortage

**Start:** wood=3, rope=1  
**Expected:** solvable · **Plan:** move_to_riverbank, repair_bridge, cross_bridge, collect_supplies, cross_bridge, move_to_camp  
**Greedy:** **greedy fails** (returns None)

Like scenario 02 with an extra wood. Wood was never the problem: the raft still spends the only rope, collection fails, and HTN must backtrack to bridge repair (leaving 1 wood unused). Greedy fails just as in 02. The bottleneck resource decides whether the trap is live.
