.PHONY: dev test checks

dev:
	python scripts/dev.py

test:
	python -m pytest -q tests

checks:
	python scripts/run_checks.py
