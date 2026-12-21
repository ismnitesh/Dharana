FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --no-cache

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONPATH=/app/src PATH="/app/.venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 GRAPHITI_TELEMETRY_ENABLED=false
COPY --from=build /app/.venv /app/.venv
COPY src/ src/
COPY migrations/ migrations/
COPY alembic.ini ./
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn","dharana.app:create_app","--factory","--host","0.0.0.0","--port","8000","--no-access-log","--no-proxy-headers"]
