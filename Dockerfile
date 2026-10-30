FROM ghcr.io/astral-sh/uv:0.9.13 AS uv
FROM python:3.12-slim
COPY --from=uv /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY backend/pyproject.toml backend/pyproject.toml
COPY ml/pyproject.toml ml/pyproject.toml
RUN uv sync --locked --no-install-workspace --no-dev
COPY backend backend
COPY ml ml
COPY deploy deploy
COPY scripts scripts
COPY simulator simulator
COPY knowledge knowledge
RUN uv sync --locked --no-dev && useradd --uid 10001 --create-home fraud
ENV PATH="/app/.venv/bin:$PATH" PYTHONPATH="/app/backend:/app/ml"
USER fraud
CMD ["uvicorn", "app.event_api:app", "--host", "0.0.0.0", "--port", "8000"]
