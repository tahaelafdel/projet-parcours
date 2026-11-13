PYTHON ?= python
ifeq ($(OS),Windows_NT)
VENV_PYTHON := .venv/Scripts/python.exe
else
VENV_PYTHON := .venv/bin/python
endif

.PHONY: setup test dev run replay experiments
setup:
	$(PYTHON) -m venv .venv
	$(VENV_PYTHON) -m pip install -r requirements.lock

test:
	$(VENV_PYTHON) -m ruff check backend tests
	$(VENV_PYTHON) -m ruff format --check backend tests
	$(VENV_PYTHON) -B -m unittest discover -s tests -v

dev:
	docker compose up -d --wait kafka

run:
	$(VENV_PYTHON) -B -m backend smoke --config configs/runs/smoke.yaml

replay:
	$(VENV_PYTHON) -B -m backend replay

experiments:
	$(VENV_PYTHON) -B -m backend experiments
