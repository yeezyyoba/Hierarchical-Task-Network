# Five-minute demo script

Run everything from the project folder. `python3 -m htn_starter.demo_walkthrough`
runs steps 1 to 7 in one go (`--pause` waits for Enter between steps).

| Time | Show | Command | Say |
| --- | --- | --- | --- |
| 0:00 | Tests pass | `make test` | "All instructor tests plus mine pass; nothing is skipped." |
| 0:30 | Hierarchy | `python3 -m htn_starter.demo_walkthrough` (step 1) | "One mission task, broken into prepare, reach island, collect, return. Each compound task has ordered methods with conditions." |
| 1:00 | Results table | `make all` | "Seven public scenarios, all as expected. Expansions and backtracks show how much searching each needed." |
| 1:30 | Backtracking | `python3 -m htn_starter.runner scenarios/02_bridge_repair.json` | Point at: `build_new_raft` chosen → `collect_supplies` fails, no rope → `[backtrack]` with the restored state (2 wood, 1 rope) → `repair_and_cross_bridge` → `FOUND`. |
| 2:30 | Greedy | `make compare` | "Same method order. Greedy keeps the raft and fails on 02 and 05. Local feasibility is not mission success." |
| 3:15 | Impossible and limit | `python3 -m htn_starter.runner scenarios/04_insufficient_rope.json -q` then `... 02_bridge_repair.json -q --max-expansions 3` | "`None` after trying everything; a limit stop exits 3 and is not called a failure." |
| 3:45 | Second mission | `make bridge` | "Same planner, new methods and a new goal predicate." |
| 4:15 | Extra scenarios | `make extra` | "Twelve more cases, each explained; two more rope traps where greedy fails." |
| 4:45 | Wrap up | | "Plans are always validated by replay; failures are `None`, never partial plans." |

## With the visual viewer

`make viewer` opens the page on scenario 02. Suggested use in the demo:

1. Press Play at speed 3 and let it run to the FAIL line (collect_supplies, no rope). Pause.
2. Point at the map (raft built, rope 0), then press the right arrow once: BACKTRACK,
   and the map and inventory jump back to 2 wood, 1 rope, no raft.
3. Play to the end, then press "Carry out the plan".
4. Switch to Greedy and press End: it stops after the raft and returns None.

Play mode is the best answer to "what if...?" questions and works well for the
live change:

1. Click Play. Press 4 (Build raft) at camp: refused, "must be at riverbank".
2. Press 1, 4, 7 (walk, build raft, cross): you are on the island with 0 rope.
3. Press 8 (Collect): refused, no rope. Press "Ask the planner": None.
4. Press Reset, then "Let the planner finish": it repairs the bridge instead.
5. "Watch how it decided" shows that planning run in Watch mode.

If the browser misbehaves, the command-line steps above show the same thing.

For the live change, see [LIVE_CHANGE.md](LIVE_CHANGE.md).
