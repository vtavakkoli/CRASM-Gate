.PHONY: install install-dev build lint lint-delivery unit-test research-test test check \
	example-opcua-aas example-aas-opcua \
	benchmark-crasm benchmark-gate final-report \
	research-smoke research-publication real-world evaluation evaluation-smoke \
	docker-sample-validate docker-full-run docker-run-scenario docker-evaluate docker-report

install:
	pip install --no-build-isolation -e .

install-dev:
	pip install --no-build-isolation -e ".[dev]"

build:
	python -m build

lint:
	ruff check crasm isynkgr benchmark tests

lint-delivery:
	ruff check crasm isynkgr/translator.py isynkgr/cli.py isynkgr/__main__.py tests/unit tests/test_crasm_naming.py

unit-test:
	PYTHONPATH=. pytest -q tests/unit

research-test:
	PYTHONPATH=. pytest -q \
		tests/test_scientific_contract.py \
		tests/test_research_statistics.py \
		tests/test_research_seeding.py \
		tests/test_research_splits.py \
		tests/test_real_world_parsers.py \
		tests/test_external_matchers.py \
		tests/test_external_baseline_evaluation.py \
		tests/test_evaluation_pipeline.py \
		tests/test_evaluation_container_contract.py \
		tests/test_crasm_naming.py

test:
	PYTHONPATH=. pytest -q

check: lint-delivery unit-test research-test build

example-opcua-aas:
	PYTHONPATH=. python examples/translate_opcua_to_aas.py

example-aas-opcua:
	PYTHONPATH=. python examples/translate_aas_to_opcua.py

benchmark-crasm:
	PYTHONPATH=. python -m benchmark.run --scenario crasm --out artifacts/crasm

benchmark-gate:
	PYTHONPATH=. python -m benchmark.run --scenario crasm_gate --out artifacts/crasm_gate

final-report:
	PYTHONPATH=. python -m benchmark.final_report

research-smoke:
	PYTHONPATH=. python -m benchmark.research.multiseed --replicates 2 --profile fast --batch-id smoke

research-publication:
	PYTHONPATH=. python -m benchmark.research.multiseed --replicates 30 --publication --batch-id paper_30seed

real-world:
	PYTHONPATH=. python -m benchmark.real_world.run

evaluation:
	docker compose --profile evaluation up --build --abort-on-container-exit --exit-code-from evaluation

evaluation-smoke:
	EVALUATION_MODE=smoke docker compose --profile evaluation up --build --abort-on-container-exit --exit-code-from evaluation

docker-sample-validate:
	docker compose --profile sample up --build --abort-on-container-exit --exit-code-from sample-validate sample-validate

docker-full-run:
	docker compose --profile full up --build --abort-on-container-exit --exit-code-from full-run full-run

docker-run-scenario:
	docker compose --profile scenario up --build --abort-on-container-exit --exit-code-from run-scenario run-scenario

docker-evaluate:
	docker compose --profile tools run --rm evaluate

docker-report:
	docker compose --profile tools run --rm report
