PYTHON ?= python3

.PHONY: help test demo run

help:
	@echo "make test   - run all unit tests"
	@echo "make demo   - run the manual simulator demo"
	@echo "make run    - plan the default scenario (02)"

test:
	$(PYTHON) -m unittest discover -s tests -v

demo:
	$(PYTHON) -m htn_starter.demo

run:
	$(PYTHON) -m htn_starter.runner
