# Extra scenarios

Twelve additional starting states for the supplies mission, in
`scenarios/extra/`. Each one checks a specific rule or method. The expected
result was worked out by hand from the world rules before running the planner,
and the planner's actual result is pinned in `tests/test_extra_scenarios.py`.

```sh
python3 -m htn_starter.runner scenarios/extra            # results table
python3 -m htn_starter.runner --compare scenarios/extra  # HTN versus greedy
```

Every state lists only what differs from the defaults: at camp, 0 wood,
0 rope, empty store, bridge broken, no raft, supplies not collected.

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
