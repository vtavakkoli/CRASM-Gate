FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md LICENSE /app/
COPY isynkgr /app/isynkgr
COPY benchmark /app/benchmark
COPY tests /app/tests

RUN pip install --no-cache-dir -e ".[dev]" requests==2.32.3 pydantic==2.9.2

ENV PYTHONUNBUFFERED=1

CMD ["python", "-u", "-m", "benchmark.evaluation_pipeline"]
