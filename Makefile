PYTHON ?= python3
PIP ?= pip

.PHONY: setup fmt lint test run-insurer run-consultant

setup:
	$(PIP) install -U pip
	$(PIP) install -e ./insurer_agent -e ./consultant_agent
	$(PIP) install black ruff pytest

fmt:
	black insurer_agent consultant_agent

lint:
	ruff check insurer_agent consultant_agent

test:
	pytest

run-insurer:
	$(PYTHON) -m insurer_agent.cli produce-claims && \
	$(PYTHON) -m insurer_agent.cli ingest-results

run-consultant:
	$(PYTHON) -m consultant_agent.cli process

