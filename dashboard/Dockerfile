FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir uv==0.11.14

FROM base AS api
WORKDIR /app
COPY prefect/prefect-workers/requirements.txt ./requirements.txt
RUN uv pip install --system --no-cache -r requirements.txt
COPY prefect/prefect-workers/api/ ./api/
CMD ["python", "-m", "uvicorn", "api.app:app", "--host", "0.0.0.0", "--port", "8000"]

FROM base AS dashboard
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1
RUN /app/.venv/bin/python -m playwright install --with-deps chromium
COPY src/ ./src/
COPY agente/ ./agente/
COPY dashboard/ ./dashboard/
CMD ["/app/.venv/bin/python", "-m", "dashboard.app"]
