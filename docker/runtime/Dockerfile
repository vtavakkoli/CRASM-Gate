FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN useradd --create-home --uid 10001 appuser

COPY pyproject.toml README.md LICENSE ./
COPY crasm ./crasm
COPY isynkgr ./isynkgr

RUN python -m pip install --no-cache-dir . \
    && python -c "import crasm; assert crasm.CRASM_MODE == 'crasm'; assert crasm.CRASM_GATE_MODE == 'crasm_gate'" \
    && rm -rf /root/.cache/pip

USER appuser

ENTRYPOINT ["crasm-translate"]
CMD ["--help"]
