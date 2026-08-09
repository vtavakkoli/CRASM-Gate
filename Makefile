.PHONY: install install-dev build lint lint-delivery unit-test research-test test check \
	example-opcua-aas example-aas-opcua \
	benchmark-small benchmark-full reproduce final-report \
	docker-sample-validate docker-full-run docker-run-scenario docker-evaluate docker-report

install:
	pip install --no-build-isolation -e .

install-dev:
	pip install --no-build-isolation -e ".[dev]"

build:
	python -m build

# Full-repository lint is retained for maintainers. The delivery quality gate is
# intentionally scoped because research/benchmark code is preserved as-is.
lint:
	ruff check isynkgr benchmark tests

lint-delivery:
	ruff check isynkgr/translator.py isynkgr/cli.py isynkgr/__main__.py tests/unit

unit-test:
	PYTHONPATH=. pytest -q tests/unit

research-test:
	PYTHONPATH=. pytest -q tests/test_scientific_contract.py

test:
	PYTHONPATH=. pytest -q

check: lint-delivery unit-test research-test build

example-opcua-aas:
	PYTHONPATH=. python examples/translate_opcua_to_aas.py

example-aas-opcua:
	PYTHONPATH=. python examples/translate_aas_to_opcua.py

benchmark-small:
	PYTHONPATH=. python -m benchmark.harness

benchmark-full:
	FULL=1 PYTHONPATH=. python -m benchmark.harness

reproduce:
	PYTHONPATH=. python -m benchmark.harness && PYTHONPATH=. python -m benchmark.harness

final-report:
	PYTHONPATH=. python -m benchmark.final_report

docker-sample-validate:
	docker compose up --build sample-validate

docker-full-run:
	docker compose up --build full-run

docker-run-scenario:
	docker compose up --build run-scenario

docker-evaluate:
	docker compose run --rm evaluate

docker-report:
	docker compose run --rm report
