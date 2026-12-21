---
title: Operate the worker
group: Operations
order: 14
---
Start with migrated PostgreSQL, Redis and a dedicated FalkorDB instance. The gateway can answer episode lookups independently of graph extraction.

## Start extraction

> Processing queued jobs sends redacted data to the configured model provider and may incur charges. Confirm the intended project, environment and model credentials first.

```sh
PYTHONPATH=src uv run --env-file .env python -m dharana.worker.runner
```

The worker consumes `dharana:ingest`. Keep the concurrency limit within the database connection budget. Monitor episode status with get_episode.

## Failed jobs

The worker retries extraction up to three attempts with increasing delays. Exhausted jobs are marked failed and routed to `dharana:ingest:dlq`. Identify the episode by ID and inspect provider availability, credentials and graph connectivity. Avoid logging source content.

Restart the worker after an infrastructure outage so pending entries can be reclaimed. A terminal failed entry needs operator investigation. Repeating a deduplicated write is not a reliable replay mechanism.

## Database checks

```sh
uv run --env-file .env alembic current
uv run --env-file .env alembic check
```

Compare migration state with the intended checkout. Use disposable databases and queue instances for integration tests. These tests write records and streams.

## Rehearse HTTPS locally

From the repository root, run `sh deploy/rehearse.sh` with Docker Compose, OpenSSL 3+ and uv. The isolated stack starts Keycloak and Nginx, checks discovery and uses a temporary account to record and retrieve a synthetic memory. It publishes no ports and removes the test containers on exit.

For a running gateway, scrape `http://127.0.0.1:8000/metrics` from its network namespace. The public proxy blocks this route. Import `deploy/dashboard.json` into Grafana for tool latency, outcomes, HTTP status and redaction counts.
