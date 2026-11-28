# Code map: where everything is

Use this page to answer "where is that in the code?" quickly. Files marked
**(starter)** came from the instructor; the rest were written for this
project.

## If someone asks...

| Question | File | Name to point at |
| --- | --- | --- |
| Where is the task hierarchy? | `htn_starter/domain.py` | `METHODS` (bottom of the file) |
| Where is one method defined? | `htn_starter/domain.py` | e.g. `build_new_raft`, `repair_and_cross_bridge` |
| How does a method decide it applies? | `htn_starter/domain.py` | `HTNMethod.why_not_applicable` and the `requirements` field |
| Why is the raft tried before the repair? | `htn_starter/domain.py` | comment above `build_new_raft`, order in `METHODS[REACH_ISLAND]` |
| Where does planning start? | `htn_starter/planner.py` | `plan()` and `plan_with_details()` |
| Where is the recursion? | `htn_starter/planner.py` | `_HTNSearch.solve_tasks` |
| Where is backtracking? | `htn_starter/planner.py` | the `for method in ...` loop in `_HTNSearch.expand_compound_task` |
| Where are actions simulated? | `htn_starter/planner.py` | `_HTNSearch.apply_primitive_action` |
| How is the original state preserved? | `htn_starter/world.py` **(starter)** | `State` is `frozen=True`; actions return a new `State` |
| Where are the search limits? | `htn_starter/planner.py` | `SearchLimits`, `SearchLimitReached` |
| Where is cycle detection? | `htn_starter/planner.py` | top of `_HTNSearch.expand_compound_task` (`ancestors`) |
| How is a limit told apart from failure? | `htn_starter/planner.py` | `Status.LIMIT_REACHED` vs `Status.FAILURE`; `plan()` raises `SearchLimitReached` |
| Where is the greedy planner? | `htn_starter/greedy_planner.py` | `greedy_plan()`; the switch is `greedy=True` in `_HTNSearch` |
| Where is the comparison? | `htn_starter/compare_planners.py` | `compare_htn_and_greedy()` |
| Where is the second mission? | `htn_starter/missions.py` and `htn_starter/domain.py` | `BRIDGE`, `bridge_mission_success`; methods `bridge_done_at_camp`, `fix_bridge_and_go_home` |
| Where are plans validated? | `htn_starter/validation.py` **(starter)** | `validate_plan()` |
| Where are the traces written? | `htn_starter/planner.py`, `htn_starter/trace.py` **(starter)** | every `self.trace.record(...)` call |
| How does the viewer see the planner? | `htn_starter/planner.py` | `PlanEvent` and `_HTNSearch.emit`; `plan_with_details(on_event=...)` |
| Where is the viewer's server? | `htn_starter/viewer.py` | `handle_plan_request`, `handle_act_request` |
| Where does the viewer draw the map / log / tree? | `htn_starter/viewer_page/` | `map_view.js`, `event_log.js`, `task_tree.js` |
| Where is Play mode? | `htn_starter/viewer_page/play_mode.js` | `PlayMode.act`, `askPlanner`, `letPlannerFinish`; rules checked in `viewer.py` `handle_act_request` |

## Every file

### Planner code (`htn_starter/`)

| File | What it contains |
| --- | --- |
| `world.py` **(starter)** | `State` (the frozen world state), `mission_success`, `display` |
| `actions.py` **(starter)** | the eight primitive actions, `ACTIONS`, `apply_action` |
| `domain.py` | the HTN domain: `HTNMethod`, requirement builders (`at`, `wood_at_least`, ...), every method, the `METHODS` registry, `is_primitive`, `is_compound`, `why_method_not_applicable`, `check_methods_are_valid` |
| `planner.py` | the HTN search: `plan`, `plan_with_details`, `_HTNSearch` (`solve_tasks`, `expand_compound_task`, `apply_primitive_action`), `SearchLimits`, `SearchStats`, `PlanOutcome`, `Status`, `SearchLimitReached`, `UnknownTaskError`, `describe_state` |
| `greedy_planner.py` | the greedy baseline: `greedy_plan`, `greedy_plan_with_details` |
| `compare_planners.py` | HTN versus greedy: `compare_htn_and_greedy`, `Comparison`, `comparison_table` |
| `missions.py` | `Mission`, the two missions `SUPPLIES` and `BRIDGE`, `bridge_mission_success`, `MISSIONS` |
| `runner.py` **(starter, extended)** | the command line: `run_scenario`, `print_report`, `run_all_scenarios_in_folder`, `compare_planners_in_folder`, `save_trace`, `main` |
| `results_table.py` | turns runs into tables: `make_result_row`, `text_table`, `markdown_table`, `summary_line` |
| `results_page.py` | generates `docs/RESULTS.md`: `build_results_page` |
| `event_recorder.py` | runs the planner with a listener and returns every event as JSON-ready data: `record_planning_run`, `state_to_dict`, `state_from_dict` |
| `scenario_catalog.py` | all 23 scenarios with safe ids such as `public/02_bridge_repair`: `list_all_scenarios`, `find_scenario`, `catalog_as_data` |
| `viewer.py` | the local viewer server (`python3 -m htn_starter.viewer`): `handle_plan_request`, `handle_act_request`, `handle_possible_actions_request`, `make_server` |
| `viewer_page/index.html` | the viewer page layout |
| `viewer_page/style.css` | the viewer's look |
| `viewer_page/api.js` | the page's calls to the server |
| `viewer_page/map_view.js` | draws camp, riverbank, river, island, raft, bridge and the character |
| `viewer_page/event_log.js` | turns events into log lines (EXPAND, TRY, FAIL, BACKTRACK...) and captions |
| `viewer_page/task_tree.js` | colours each method: rejected, trying, failed, used |
| `viewer_page/playback.js` | play, pause, step and jump through a run |
| `viewer_page/play_mode.js` | Play mode: your moves, undo, "Ask the planner", "Let the planner finish" |
| `viewer_page/app.js` | wires the page together; "Carry out the plan" |
| `demo_walkthrough.py` | the scripted demo: `show_task_hierarchy`, `show_backtracking`, `show_greedy_vs_htn`, ... |
| `demo.py` **(starter)** | the instructor's manual simulator demo (no planner) |
| `scenarios.py` **(starter)** | `Scenario`, `load_scenario` |
| `trace.py` **(starter)** | `Trace` with `record` and `render` |
| `validation.py` **(starter)** | `validate_plan`, `PlanValidationError` |

### Scenarios (`scenarios/`)

| Folder | What it contains |
| --- | --- |
| `scenarios/*.json` **(starter)** | the seven public scenarios, 01 to 07 |
| `scenarios/extra/` | twelve extra supplies-mission scenarios, x01 to x12 |
| `scenarios/bridge_mission/` | four second-mission scenarios, b1 to b4 |

### Tests (`tests/`)

| File | What it checks |
| --- | --- |
| `test_simulator.py` **(starter)** | actions, state rules, loader, validator |
| `test_domain.py` | method conditions and the registry |
| `test_planner.py` **(starter placeholders, now real)** | public scenarios, exact plans, backtracking, `[]` vs `None`, unchanged input, errors, cycles, limits, statistics, traces |
| `test_greedy_planner.py` | greedy agrees with HTN except in the rope trap |
| `test_compare_planners.py` | the comparison table |
| `test_second_mission.py` | `repair_bridge_and_return` |
| `test_extra_scenarios.py` | pinned results for x01 to x12 |
| `test_live_changes.py` | every prediction in `LIVE_CHANGE.md` |
| `test_plan_events.py` | the event listener reports the rope-trap story with correct states |
| `test_event_recorder.py`, `test_scenario_catalog.py`, `test_viewer_server.py` | event JSON, scenario ids, and the viewer server over real HTTP |
| `test_runner.py` | command-line options and exit codes |
| `test_results_table.py`, `test_results_page.py` | tables and the generated results page |
| `test_demo_walkthrough.py` | the demo walkthrough runs end to end |
| `helpers.py` | shared test helpers (`plan_with_trace`, `scenario`, `first_index`) |

### Documents (`docs/`)

| File | What it explains |
| --- | --- |
| `HIERARCHY.md` | every task, method and condition |
| `ALGORITHM.md` | the search, backtracking and safeguards |
| `GREEDY_VS_HTN.md` | the comparison and scenario 02 |
| `EXTRA_SCENARIOS.md` | the twelve extra scenarios |
| `LIVE_CHANGE.md` | predicted effects of small changes |
| `DEMO.md` | the five-minute demo script |
| `RESULTS.md` | generated results tables |
| `CODE_MAP.md` | this page |
| `STARTER_BRIEF.md` **(starter)** | the instructor's original README and rules |
