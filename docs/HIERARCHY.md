# Task hierarchy

The planner receives one task, `retrieve_supplies`, and breaks it down until
only primitive actions remain. Compound tasks are shown in **bold**, primitive
actions in `code`. Methods are listed in the order the planner tries them.

```
retrieve_supplies
├── mission_complete        (supplies collected, at camp)   -> nothing
├── return_with_supplies    (supplies collected, not camp)  -> return_to_camp
└── full_trip               (supplies not collected)
        ├── prepare_resources
        ├── reach_island
        ├── collect_supplies   (primitive: needs 1 rope, keeps it)
        └── return_to_camp
```

## Compound tasks and their methods

### retrieve_supplies: the mission

| Method | Applies when | Subtasks |
| --- | --- | --- |
| `mission_complete` | supplies collected and at camp | none (empty plan) |
| `return_with_supplies` | supplies collected, not at camp | **return_to_camp** |
| `full_trip` | supplies not collected | **prepare_resources**, **reach_island**, `collect_supplies`, **return_to_camp** |

### prepare_resources: pick up materials from the camp store

| Method | Applies when | Subtasks |
| --- | --- | --- |
| `gather_at_camp` | at camp, store not empty | `gather_materials` |
| `walk_back_and_gather` | at riverbank, store not empty | `move_to_camp`, `gather_materials` |
| `skip_preparation` | always | none |

Gathering is tried first because extra materials never hurt: the store is
emptied into the inventory and nothing is lost.

### reach_island: get across the river

| Method | Applies when | Subtasks |
| --- | --- | --- |
| `already_on_island` | on the island | none |
| `cross_usable_bridge` | not on island, bridge usable | **go_to_riverbank**, `cross_bridge` |
| `use_existing_raft` | not on island, raft at riverbank | **go_to_riverbank**, `cross_raft` |
| `build_new_raft` | not on island, no raft, 1 wood, 1 rope | **go_to_riverbank**, `build_raft`, `cross_raft` |
| `repair_and_cross_bridge` | not on island, bridge broken, 2 wood | **go_to_riverbank**, `repair_bridge`, `cross_bridge` |

Free crossings come first. Of the two that cost materials, `build_new_raft`
comes first as the brief requires. It costs less wood but spends one rope,
and `collect_supplies` needs a rope afterwards. With exactly one rope (scenario
02) the raft branch reaches the island and then fails, so the planner must
backtrack to bridge repair.

### go_to_riverbank: shared helper

| Method | Applies when | Subtasks |
| --- | --- | --- |
| `already_at_riverbank` | at riverbank | none |
| `walk_from_camp` | at camp | `move_to_riverbank` |

### return_to_camp: come home

| Method | Applies when | Subtasks |
| --- | --- | --- |
| `already_at_camp` | at camp | none |
| `walk_from_riverbank` | at riverbank | `move_to_camp` |
| `cross_back_by_bridge` | on island, bridge usable | `cross_bridge`, `move_to_camp` |
| `cross_back_by_raft` | on island, raft on island | `cross_raft`, `move_to_camp` |

## Design rules

- Methods only decide how to break a task down. They never change the state;
  the planner simulates primitive actions to find out whether a plan works.
- A method's conditions passing only means it is worth trying. It does not
  prove the rest of the plan will succeed. That is what backtracking is for.
- No method refers to a scenario. Every decision reads the current state.

## Second mission: repair_bridge_and_return

Goal: the bridge is usable and the character is at camp. Supplies are not
needed. The planner code is unchanged; the mission only adds methods and a
goal predicate (`htn_starter/missions.py`), and the validator checks that goal.

```
repair_bridge_and_return
├── bridge_done_at_camp      (bridge usable, at camp)  -> nothing
└── fix_bridge_and_go_home
        ├── prepare_resources        (reused)
        ├── ensure_bridge_usable
        │     ├── bridge_already_usable   -> nothing
        │     └── repair_at_riverbank     (broken, 2 wood)
        │            -> go_to_riverbank, repair_bridge
        └── return_to_camp           (reused)
```

`go_to_riverbank` gained one method, `raft_from_island` (on the island with a
raft there: `cross_raft`), so the mission also works from an island start.

| Scenario (`scenarios/bridge_mission/`) | Start | Expected | Plan |
| --- | --- | --- | --- |
| `b1_already_usable` | bridge usable, at camp | solvable | `[]`: nothing to do |
| `b2_wood_in_store` | 2 wood in the camp store | solvable | gather, walk, repair, walk back |
| `b3_insufficient_wood` | 1 wood, 2 rope | impossible | `None`: repair needs 2 wood; rope does not help |
| `b4_island_with_raft` | on island, raft there, 2 wood | solvable | raft back, repair, walk to camp |
