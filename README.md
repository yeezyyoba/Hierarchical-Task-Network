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
make run    # plan the default scenario
make demo   # manual simulator demo (no planner)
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
| `tests/test_runner.py` | the command-line runner and its exit codes |

Every successful plan in the tests is replayed with the independent
validator, and failure is always checked with `is None`.

## Roadmap

- [x] Project setup
- [x] Task hierarchy and methods ([docs/HIERARCHY.md](docs/HIERARCHY.md))
- [x] Recursive planner with backtracking and search limits ([docs/ALGORITHM.md](docs/ALGORITHM.md))
- [x] Planner tests and decision traces
- [ ] Greedy planner comparison
- [ ] Second mission: `repair_bridge_and_return`
- [ ] Extra scenarios with explained outcomes
- [ ] Results table and demo script
