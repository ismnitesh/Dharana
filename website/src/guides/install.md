---
title: Installation
group: Getting started
order: 2
---
Run the gateway on loopback to verify the storage and MCP paths before running a worker. The static website has a separate build and does not start these services.

## Prerequisites

Use a project checkout, Python 3.12 or later, uv, Docker Compose and a development identity provider. You need its HTTPS issuer and signing key endpoint to make authenticated calls. Use a clean local database for the walkthrough.

## Prepare the services

Run from the repository root. Copy the template only if you do not already have a private configuration.

```sh
uv sync --all-extras
test -f .env || cp .env.example .env
```

Replace the local password placeholder and match the database URL to the Compose credentials. Fill in the [gateway settings](/docs/config.html) and keep the file private. Placeholder issuer URLs cannot verify real tokens.

```sh
docker compose up -d
docker compose ps
uv run --env-file .env alembic upgrade head
uv run --env-file .env alembic check
```

Wait for the services to become healthy before applying migrations. Check the target URL first because migrations change schema.

## Start the gateway

```sh
uv run --env-file .env uvicorn dharana.app:create_app --factory --app-dir src --host 127.0.0.1 --port 8000
```

In a second terminal check both probes.

```sh
curl -i http://127.0.0.1:8000/healthz
curl -i http://127.0.0.1:8000/readyz
```

Expect HTTP 200 from both. Readiness checks PostgreSQL and Redis. It does not prove that token validation or graph extraction works. Continue to [your first memory](/docs/first.html).

## Stop the stack

Stop the local processes with Ctrl+C, then run `docker compose down`. Named volumes retain the local records for the next session.
