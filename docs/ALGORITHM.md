# How the planner searches

`plan(state, tasks, trace)` works on an ordered list of tasks. It always looks
at the first task and keeps the rest waiting. The code is in
`htn_starter/planner.py`, class `_HTNSearch`: `solve_tasks` picks the next
task, `expand_compound_task` tries methods and backtracks, and
`apply_primitive_action` simulates an action.

```
solve_tasks(state, [first, *rest])
    no tasks left            -> success: return the actions collected so far
    first is primitive       -> simulate it on `state`
                                  preconditions fail -> this branch fails
                                  otherwise          -> solve_tasks(new_state, rest)
    first is compound        -> for each method, in order:
                                  conditions fail    -> trace why, try the next
                                  conditions hold    -> solve_tasks(state, subtasks + rest)
                                  that succeeded     -> return it
                                  that failed        -> backtrack, try the next
                                no method worked   -> this branch fails
```

## Why later failures come back to earlier choices

When a method is chosen, its subtasks are put **in front of all the tasks
that were still waiting**. So the recursive call does not only check the
method's own subtasks; it checks the whole rest of the mission. If
`collect_supplies` fails three levels later, the failure travels back up to
the `reach_island` loop, which then tries `repair_and_cross_bridge`.

## Why backtracking cannot leak resources

`State` is a frozen dataclass and every action returns a new `State`. Each
branch holds its own state value. When the planner moves on to the next
method it simply uses the `state` it had before trying the failed one, so the
rope spent by `build_raft` in the failed branch is still there.

## Results

| Result | Meaning |
| --- | --- |
| `[...]` | a full plan; the runner replays it with the validator |
| `[]` | success with nothing to do (for example the mission is already complete) |
| `None` | every applicable method combination was tried and none worked |
| `SearchLimitReached` | a safeguard stopped the search early; this proves nothing |

Callers must test `result is None`, because `[]` is falsy but is a success.

## Safeguards

| Safeguard | Default | What it stops |
| --- | --- | --- |
| cycle check | always on | a task re-expanding itself in the same state, e.g. a method that returns its own task |
| `max_depth` | 40 levels | decompositions that keep going deeper |
| `max_expansions` | 5,000 | searches with too many alternatives to finish |

A cycle is an ordinary failure for that branch because repeating it can never
help. The two limits are different: hitting them means "gave up", so
`plan()` raises `SearchLimitReached` and `plan_with_details()` reports
`Status.LIMIT_REACHED` instead of returning `None`.

## Input rules

- The input state and task list are never changed.
- A task name that is neither an action nor a compound task raises
  `UnknownTaskError`, because a typo should not look like "no plan exists".
