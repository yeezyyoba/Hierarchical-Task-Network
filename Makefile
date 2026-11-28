PYTHON ?= python3

.PHONY: help test lint demo run all traces results compare bridge extra walkthrough report viewer

help:
	@echo "make test     - run all unit tests"
	@echo "make lint     - run ruff (if installed)"
	@echo "make demo     - run the manual simulator demo"
	@echo "make run      - plan the default scenario (02) with a full trace"
	@echo "make all      - run every public scenario and print a results table"
	@echo "make traces   - save one trace file per scenario in out/traces/"
	@echo "make results  - print the results table as Markdown"
	@echo "make compare  - HTN versus greedy on every scenario"
	@echo "make bridge   - run the second mission's scenarios"
	@echo "make extra    - run the extra scenarios and compare with greedy"
	@echo "make walkthrough - scripted walkthrough for the demo"
	@echo "make report   - regenerate docs/RESULTS.md"
	@echo "make viewer   - open the visual planner viewer in the browser"

test:
	$(PYTHON) -m unittest discover -s tests -v

lint:
	ruff check .

demo:
	$(PYTHON) -m htn_starter.demo

run:
	$(PYTHON) -m htn_starter.runner --stats

all:
	$(PYTHON) -m htn_starter.runner --all

traces:
	$(PYTHON) -m htn_starter.runner --all --trace-dir out/traces

results:
	$(PYTHON) -m htn_starter.runner --all --markdown

compare:
	$(PYTHON) -m htn_starter.runner --compare

bridge:
	$(PYTHON) -m htn_starter.runner scenarios/bridge_mission --mission repair_bridge_and_return

extra:
	$(PYTHON) -m htn_starter.runner scenarios/extra
	$(PYTHON) -m htn_starter.runner --compare scenarios/extra

walkthrough:
	$(PYTHON) -m htn_starter.demo_walkthrough

report:
	$(PYTHON) -m htn_starter.results_page

viewer:
	$(PYTHON) -m htn_starter.viewer
