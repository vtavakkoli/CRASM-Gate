FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY pyproject.toml README.md /app/
COPY crasm /app/crasm
COPY isynkgr /app/isynkgr
COPY benchmark /app/benchmark

RUN pip install --no-cache-dir ".[benchmark]" requests==2.32.3

CMD ["python", "-u", "-m", "benchmark.run_sut"]
