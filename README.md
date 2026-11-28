# Hierarchical Task Network planner: island supplies

[![tests](https://github.com/yeezyyoba/Hierarchical-Task-Network/actions/workflows/tests.yml/badge.svg)](https://github.com/yeezyyoba/Hierarchical-Task-Network/actions/workflows/tests.yml)

An HTN (Hierarchical Task Network) planner written in plain Python 3.10+ with no
external dependencies. A character starts at camp, must collect supplies from an
island and come back. The planner breaks that mission into smaller tasks, tries
alternative methods, simulates every action on a copy of the world, and
backtracks when an earlier choice causes a later failure.

Built for the iCog Labs HTN planning training. The world rules come from the
instructor's starter project; see [docs/STARTER_BRIEF.md](docs/STARTER_BRIEF.md).

## Quick start

```sh
make test   # run every test
make all    # run all 7 public scenarios and print a results table
make run    # plan scenario 02 (the rope trap) with a full trace and statistics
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

Exit codes: `0` validated success or expected failure, `1` bad input or a
result that disagrees with the scenario, `3` search limit reached.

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
| `tests/test_greedy.py`, `tests/test_compare.py` | the greedy baseline and the comparison table |
| `tests/test_results.py` | results tables |
| `tests/test_runner.py` | the command-line runner and its exit codes |

Every successful plan in the tests is replayed with the independent
validator, and failure is always checked with `is None`.

## Roadmap

- [x] Project setup
- [x] Task hierarchy and methods ([docs/HIERARCHY.md](docs/HIERARCHY.md))
- [x] Recursive planner with backtracking and search limits ([docs/ALGORITHM.md](docs/ALGORITHM.md))
- [x] Planner tests and decision traces
- [x] Greedy planner comparison
- [ ] Second mission: `repair_bridge_and_return`
- [ ] Extra scenarios with explained outcomes
- [ ] Results table and demo script
