PYTHON ?= python

.DEFAULT_GOAL := check

.PHONY: setup format format-check lint typecheck test unittest check gate

setup:
	$(PYTHON) -m pip install -e '.[dev]'

format:
	$(PYTHON) -m ruff format .

format-check:
	$(PYTHON) -m ruff format --check .

lint:
	$(PYTHON) -m ruff check .

typecheck:
	$(PYTHON) -m mypy src performance_engine

test:
	$(PYTHON) -m pytest -q

unittest:
	$(PYTHON) -m unittest discover -v

check:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m mypy src performance_engine
	$(PYTHON) -m pytest -q
	$(PYTHON) -m unittest discover -v
	git diff --check
	git diff --cached --check

gate: check
	@echo "LOCAL_ENGINEERING_GATE=PASS"
	@echo "RELEASE_STATUS=HOLD_PENDING_INDEPENDENT_VALIDATION"
	@echo "CONTROL_PLANE_AUTHORIZATION=NOT_EVALUATED"
