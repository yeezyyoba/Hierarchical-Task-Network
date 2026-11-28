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
