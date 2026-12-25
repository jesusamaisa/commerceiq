# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:0.9-python3.12-bookworm-slim AS api
# LightGBM needs the OpenMP runtime.
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH" MPLCONFIGDIR=/tmp/mpl
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev --no-install-project
COPY src ./src
COPY sql ./sql
COPY dbt ./dbt
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev
RUN useradd --create-home app
USER app
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=4)"]
CMD ["uvicorn", "commerceiq.api:app", "--host", "0.0.0.0", "--port", "8000"]

# Airflow keeps its own Python environment; the pipeline runs from a separate one, so their
# dependencies can never conflict.
FROM apache/airflow:slim-3.4.1-python3.12 AS airflow
USER root
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY --from=api /usr/local/bin/uv /usr/local/bin/uv
RUN mkdir -p /opt/commerceiq && chown airflow:0 /opt/commerceiq
USER airflow
WORKDIR /opt/commerceiq
ENV UV_LINK_MODE=copy MPLCONFIGDIR=/tmp/mpl
COPY --chown=airflow:0 pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project --no-cache
COPY --chown=airflow:0 src ./src
COPY --chown=airflow:0 sql ./sql
COPY --chown=airflow:0 dbt ./dbt
COPY --chown=airflow:0 dags ./dags
RUN uv sync --frozen --no-dev --no-cache && mkdir -p models reports data
CMD ["standalone"]
