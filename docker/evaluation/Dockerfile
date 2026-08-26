FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md LICENSE /app/
COPY crasm /app/crasm
COPY isynkgr /app/isynkgr
COPY benchmark /app/benchmark
COPY tests /app/tests
COPY datasets /app/datasets

RUN pip install --no-cache-dir -e ".[dev]" requests==2.32.3 pydantic==2.9.2

# Fail during image construction if the public CRASM facade or standards registry
# is incomplete. This catches stale local checkouts before a long evaluation starts.
RUN python -c "import crasm; from isynkgr.pipeline.adaptive_candidate_ranker import ADAPTERS; required={'opcua','aas','iec61499','ieee1451','iso15926'}; missing=required-set(ADAPTERS); assert not missing, f'missing adapters: {sorted(missing)}'; assert crasm.CRASM_MODE == 'crasm'; assert crasm.CRASM_GATE_MODE == 'crasm_gate'"

ENV PYTHONUNBUFFERED=1

CMD ["python", "-u", "-m", "benchmark.evaluation_pipeline"]
