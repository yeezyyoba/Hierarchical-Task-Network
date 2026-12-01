# Hierarchical Task Network planner: island supplies

[![tests](https://github.com/yeezyyoba/Hierarchical-Task-Network/actions/workflows/tests.yml/badge.svg)](https://github.com/yeezyyoba/Hierarchical-Task-Network/actions/workflows/tests.yml)

An HTN (Hierarchical Task Network) planner written in plain Python 3.10+ with no
external dependencies. A character starts at camp, must collect supplies from an
island and come back. The planner breaks that mission into smaller tasks, tries
alternative methods, simulates every action on a copy of the world, and
backtracks when an earlier choice causes a later failure.

Built for the iCog Labs HTN planning training. The world rules come from the
instructor's starter project; see [docs/STARTER_BRIEF.md](docs/STARTER_BRIEF.md).

## Project layout

```
htn_starter/
  domain.py             task hierarchy: every method, METHODS registry
  planner.py            HTN search: plan(), backtracking, limits, traces
  greedy_planner.py     greedy baseline (same methods, no backtracking)
  compare_planners.py   HTN versus greedy
  missions.py           the two missions and their goal checks
  runner.py             command line
  results_table.py      results tables
  results_page.py       generates docs/RESULTS.md
  demo_walkthrough.py   scripted demo
  viewer.py             local server for the visual viewer
  viewer_page/          the viewer page (map, task tree, live event log)
  event_recorder.py     planner events as JSON for the viewer
  scenario_catalog.py   all 23 scenarios with safe ids
  world.py, actions.py, scenarios.py, trace.py, validation.py, demo.py   (starter)
scenarios/              7 public cases, extra/ (12), bridge_mission/ (4)
tests/                  unit and end-to-end tests (make test)
docs/                   explanations; start with CODE_MAP.md
```

## Documentation

| Document | Contents |
| --- | --- |
| [docs/CODE_MAP.md](docs/CODE_MAP.md) | every file and the function to point at for each question |
| [docs/HIERARCHY.md](docs/HIERARCHY.md) | every compound task, method and condition, both missions |
| [docs/ALGORITHM.md](docs/ALGORITHM.md) | how the search, backtracking and safeguards work |
| [docs/RESULTS.md](docs/RESULTS.md) | generated results for every scenario |
| [docs/GREEDY_VS_HTN.md](docs/GREEDY_VS_HTN.md) | the comparison and the case where they differ |
| [docs/EXTRA_SCENARIOS.md](docs/EXTRA_SCENARIOS.md) | twelve extra scenarios with explained outcomes |
| [docs/LIVE_CHANGE.md](docs/LIVE_CHANGE.md) | predicted effects of small changes (all tested) |
| [docs/DEMO.md](docs/DEMO.md) | the five-minute demo script |
| [docs/STARTER_BRIEF.md](docs/STARTER_BRIEF.md) | the instructor's original rules and brief |

## Quick start

```sh
make test   # run every test
make all    # run all 7 public scenarios and print a results table
make run    # plan scenario 02 (the rope trap) with a full trace and statistics
make walkthrough  # scripted walkthrough of everything, for the demo
```

## Running the planner

```sh
python3 -m htn_starter.runner scenarios/03_new_raft.json   # one scenario, full trace
python3 -m htn_starter.runner --all                         # results table
python3 -m htn_starter.runner --all --markdown              # table as Markdown
python3 -m htn_starter.runner --all --trace-dir out/traces  # one trace file each
```

| Option | Effect |
| --- | --- |
| `--all` / a directory path | run every scenario and print a table |
| `-q`, `--quiet` | hide the planning trace |
| `--stats` | print expansions, backtracks and other counters |
| `--trace-out FILE` | save the trace of a single run |
| `--trace-dir DIR` | with `--all`, save one trace per scenario |
| `--markdown` | with `--all`, print the table as Markdown |
| `--max-depth N`, `--max-expansions N` | change the search safeguards |
| `--greedy` | plan with the greedy baseline instead of HTN |
| `--compare` | HTN and greedy side by side for every scenario |
| `--mission NAME` | `retrieve_supplies` (default) or `repair_bridge_and_return` |

Exit codes: `0` validated success or expected failure, `1` bad input or a
result that disagrees with the scenario, `3` search limit reached.

## Visual viewer

```sh
make viewer        # or: python3 -m htn_starter.viewer
```

Opens a local page (nothing to install) that replays the real planner step by
step: a map of camp, riverbank and island, the inventory, the task tree with
each method coloured by what the planner did with it, and a live event log
(EXPAND, SKIP, TRY, ACTION, FAIL, BACKTRACK, RESULT). Play, pause, step, or
click any log line to jump to that moment; switch between HTN and greedy; after
a plan is found, "Carry out the plan" runs it through the real action rules.

![Viewer at the backtrack in scenario 02](docs/images/viewer-backtrack.png)

**Play mode** lets you move the character yourself with the action buttons
(keys 1 to 8). Each button shows whether the real preconditions allow it right
now, and every move is checked by the server. "Ask the planner" plans from
wherever you are, "Let the planner finish" carries that plan out, and "Watch how
it decided" opens the planner's run in Watch mode. Build the raft yourself in
scenario 02 and the planner will tell you the mission is no longer possible.

![Play mode after falling into the rope trap](docs/images/viewer-play-trap.png)

The page has no planning logic. The planner reports every step through an
event listener (`plan_with_details(on_event=...)`), and the server in
`htn_starter/viewer.py` sends those events to the page.

## Extra scenarios

Twelve more supplies-mission cases in `scenarios/extra/`, each with a written
explanation of its expected result in
[docs/EXTRA_SCENARIOS.md](docs/EXTRA_SCENARIOS.md): stranded rafts, camp-store
rescues, several valid plans, starts away from camp, already-finished
missions, and late failures.

```sh
make extra
```

## Second mission: repair_bridge_and_return

A second goal planned by the same, unchanged planner: make the bridge usable
and be back at camp. It adds two compound tasks and a goal predicate, and
reuses `prepare_resources`, `go_to_riverbank` and `return_to_camp`.

```sh
python3 -m htn_starter.runner scenarios/bridge_mission --mission repair_bridge_and_return
```

See the last section of [docs/HIERARCHY.md](docs/HIERARCHY.md).

## HTN versus greedy

The greedy baseline uses the same methods in the same order but never goes
back to an earlier choice. It agrees with HTN on 5 of the 7 public scenarios
and fails on 02 and 05, where building a raft is legal but spends the only
rope that `collect_supplies` needs. Details: [docs/GREEDY_VS_HTN.md](docs/GREEDY_VS_HTN.md).

```sh
make compare
```

## Tests

```sh
python3 -m unittest discover -s tests -v
```

| File | What it checks |
| --- | --- |
| `tests/test_simulator.py` | the instructor's simulator tests (unchanged) |
| `tests/test_domain.py` | method conditions and the method registry |
| `tests/test_planner.py` | public scenarios, exact plans, backtracking, the `[]`/`None` contract, unchanged input, unknown tasks, cycles and search limits |
| `tests/test_greedy_planner.py`, `tests/test_compare_planners.py` | the greedy baseline and the comparison table |
| `tests/test_extra_scenarios.py` | pinned results for the twelve extra scenarios |
| `tests/test_second_mission.py` | the `repair_bridge_and_return` mission |
| `tests/test_results_table.py`, `tests/test_results_page.py` | results tables and the generated results page |
| `tests/test_live_changes.py` | every prediction in the live-change cheat sheet |
| `tests/test_demo_walkthrough.py` | the demo walkthrough runs end to end |
| `tests/test_runner.py` | the command-line runner and its exit codes |

Every successful plan in the tests is replayed with the independent
validator, and failure is always checked with `is None`.

## Roadmap

- [x] Project setup
- [x] Task hierarchy and methods ([docs/HIERARCHY.md](docs/HIERARCHY.md))
- [x] Recursive planner with backtracking and search limits ([docs/ALGORITHM.md](docs/ALGORITHM.md))
- [x] Planner tests and decision traces
- [x] Greedy planner comparison
- [x] Second mission: `repair_bridge_and_return`
- [x] Extra scenarios with explained outcomes
- [x] Results table and demo script
