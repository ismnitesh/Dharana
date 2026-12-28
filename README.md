# Dharana

Centralized, bi-temporal memory and context service for AI agents, exposed as a remote **Model Context Protocol (MCP)** server over **Streamable HTTP** with **OAuth 2.1**.

## Why Dharana?

Engineering context gets trapped across terminal agents (`agy`, `codex`, Claude Code) and web/mobile chat sessions (Gemini). Dharana provides a single, authenticated memory layer so any connected agent can search resolved facts on demand instead of loading raw transcripts into context.

## Core Capabilities

- **Protocol-native remote MCP:** Single HTTPS `/mcp` endpoint (Streamable HTTP) with OAuth 2.1 Resource Server validation (RFC 9728 / RFC 8707).
- **Bi-temporal knowledge graph:** Tracks `valid_from` / `invalid_at` state transitions so outdated decisions are superseded without losing history.
- **Progressive disclosure:** Compact hybrid search (`search_memory`) paired with lazy episode retrieval (`get_episode`).
- **Write-side guardrails:** Secret redaction (DLP), SHA-256 deduplication, and async entity/fact reconciliation.

## Planned Stack

- **Gateway:** Python 3.12+, FastMCP (Official MCP Python SDK)
- **Auth:** OAuth 2.1 (CIMD + DCR / Manual Client Registration)
- **Storage:** PostgreSQL (episodes & audit) + `graphiti-core` (FalkorDB / Neo4j)
- **Observability:** OpenTelemetry, Prometheus, Loki, Grafana

## Status

**Phase 2** includes a local authenticated MCP gateway, durable redacted episodes and an async Graphiti worker.

## Working on Dharana

Start with the [documentation index](docs/README.md) and [engineering rules](AGENTS.md).
Track implementation progress in the [roadmap](docs/ROADMAP.md).

| Repository skill | When to use it |
|---|---|
| [`$implement-milestone`](.agents/skills/implement-milestone/SKILL.md) | Plan a milestone, write failing tests and verify the result |
| [`$write-adr`](.agents/skills/write-adr/SKILL.md) | Record an architectural decision and its tradeoffs |
| [`$verify-mcp-conformance`](.agents/skills/verify-mcp-conformance/SKILL.md) | Check gateway, authorization and retrieval behavior |

See [project settings](.codex/config.toml) for the Codex trust example.
With pre-commit installed, run `pre-commit install` from the repository root to enable the Gitleaks and Ruff hooks.

## Local development

Use Python 3.12+ and uv. Unit tests run without Docker.

```sh
uv sync --locked
uv run ruff format --check .
uv run ruff check .
uv run mypy src tests
uv run pytest
gitleaks detect --source . --redact --no-git
```

For local storage, copy `.env.example` to `.env` on first use and replace
the password placeholder with a URL-safe local password. Keep the file private.
Run `docker compose up -d` and use `docker compose down` to stop the services.
The standalone `docker-compose` command works too. Named volumes retain data.

### Offline CLI trial

Use a trusted checkout with Docker Desktop, OpenSSL 3 and uv. Run from the
repository root. First setup may download images and locked packages.
The private stack publishes no ports and needs no model keys or .env file.

```sh
sh scripts/local.sh up
sh scripts/local.sh check
```

The check uses two MCP SDK sessions. It writes synthetic episodes, tests all
five tools and verifies historical results after explicit invalidation.
To test persistence, run `sh scripts/local.sh down`, then `sh scripts/local.sh up`
and `sh scripts/local.sh check TRIAL_ID` with the printed trial slug.

Register manually from this checkout only if you want both clients connected.
The commands save an absolute script path. Check for existing entries first.

```sh
codex mcp add dharana-local -- sh "$PWD/scripts/local.sh" bridge
agy mcp add dharana-local sh "$PWD/scripts/local.sh" bridge
```

If agy stays on `initializing` after updating from an older checkout,
quit agy and reopen it. Keep the existing registration. If Docker Desktop
still serves an older bridge file, close local clients, run
`sh scripts/local.sh down` followed by `sh scripts/local.sh up`, then reopen
the clients. This preserves the named volumes.

Start fresh CLI sessions with Docker running. Use synthetic prompts since
the CLIs can send tool results to their own model providers.

1. Ask Codex to use dharana-local record_memory in project `mac-demo`, title
   `Billing database`, type `decision`, source_agent `codex`, content
   `Billing uses PostgreSQL for transactions.`
2. Ask agy to use search_memory for `Billing` in `mac-demo`, then get_episode
   on the returned ID. If still queued, check get_project_timeline and retry.
3. Reverse the roles with a different decision. Both clients share read and
   write access to the same test account. Verify the tool calls in each CLI.

The worker indexes redacted text verbatim for keyword search. Use
invalidate_fact for corrections. This trial skips embeddings, automatic
contradiction detection and interactive OAuth. See [ADR-0012](docs/adr/0012-local-clients.md).

Check services with `sh scripts/local.sh status`. Stop with `sh scripts/local.sh down`.
Named Docker volumes and private credentials in `~/.local/share/dharana-local`
persist. Keep them together and private. Rerun up to renew the local certificate
before its 30-day expiry. To disconnect, run `codex mcp remove dharana-local`
and `agy mcp remove dharana-local` before moving or switching this checkout.

### Run the gateway locally

Start PostgreSQL and Redis. In the private `.env` file set `DHARANA_ISSUER`
and `DHARANA_JWKS_URL` to the real HTTPS identity provider values. Placeholder
URLs cannot verify tokens. Apply migrations, then serve on loopback.

```sh
uv run --env-file .env alembic upgrade head
uv run --env-file .env uvicorn dharana.app:create_app --factory --app-dir src --host 127.0.0.1 --port 8000
```

Check `http://127.0.0.1:8000/readyz`. Connect MCP Inspector using Streamable HTTP
at `http://127.0.0.1:8000/mcp`. Supply a bearer access token through the
authorization header with audience `https://dharana.niteshagrawal.net/mcp`.
Use `dharana:write` for `record_memory` and `invalidate_fact`. Use
`dharana:read` for `search_memory`, `get_episode` and `get_project_timeline`.

Apply migrations through 0002 before starting the gateway. Search requires
indexed episodes and the same FalkorDB as the worker. By default it uses
keyword ranking and graph traversal. Set `DHARANA_SEARCH_API_KEY` privately
to enable OpenAI vector search. This sends redacted queries to OpenAI.

For example, call `search_memory` with
`{"project":"platform","query":"billing database"}`. Pass an RFC 3339
`as_of` timestamp for history. Use the returned `episode_id` to fetch a
source, or pass `fact_id` with a correction reason to `invalidate_fact`.

Run `uv run pytest tests/evals -qs` with all three disposable test URLs set
to measure 60 signed MCP queries over 60 synthetic episodes. The benchmark
uses local embeddings and excludes network calls to a model provider.

The [local gateway load test](docs/benchmarks/2026-12-22-local-load.md)
measured search and write latency, throughput, CPU and memory with 1–32
concurrent clients. It covered queue acknowledgement with the worker stopped.

The [offline endurance test](docs/benchmarks/2026-12-22-offline-endurance.md)
tracked queue recovery, graph growth and retrieval over five minutes with
Keycloak, TLS and the offline worker.

Gateway integration tests use ephemeral signing keys and a mock JWKS endpoint.
Set `DHARANA_TEST_REDIS_URL` to a separate disposable Redis 7 instance alongside
the PostgreSQL test URL below. They write synthetic entries to both stores.

## Migrations and PostgreSQL tests

Set `DHARANA_POSTGRES_URL` in the shell to the intended PostgreSQL database.
Alembic reads the environment directly. Apply migrations with
`uv run alembic upgrade head` and verify schema parity with `uv run alembic check`.

Integration tests commit synthetic rows. Use a dedicated disposable database.
Set `DHARANA_TEST_POSTGRES_URL` to its `postgresql+asyncpg://` URL and run:

```sh
DHARANA_POSTGRES_URL="${DHARANA_TEST_POSTGRES_URL:?}" uv run alembic upgrade head
uv run pytest
```

Without the test URL, PostgreSQL tests skip. CI provisions PostgreSQL 16,
checks migration reversibility on an empty database and runs the full suite.

## Run the extraction worker

Use PostgreSQL, Redis 7 and a dedicated FalkorDB instance on a trusted local
network. Start the Compose services and apply migrations first. Configure
`DHARANA_FALKORDB_URL` using the local redis:// endpoint from .env.example.
Set `DHARANA_SEMAPHORE_LIMIT` to 1–32 if needed (default 4). Budget one PostgreSQL connection per concurrent job per worker process.

The worker uses Graphiti's default OpenAI clients. Starting it with pending
jobs sends redacted memory data to the provider and can incur charges.
Provide `OPENAI_API_KEY` securely in the worker environment only.

```sh
PYTHONPATH=src uv run --env-file .env python -m dharana.worker.runner
```

Inspect episode status through get_episode. Failed jobs appear in
`dharana:ingest:dlq`. Restart the worker after infrastructure outages.

For offline model tests, use the disposable PostgreSQL and Redis test URLs
above and set `DHARANA_TEST_FALKORDB_URL` to a disposable FalkorDB instance.
Run `uv run pytest`. The suite uses synthetic model responses without an API
key and writes test graphs and stream entries. Missing test services skip
their respective integration tests.

## Website

The [static website](website/README.md) has a separate npm build. Its playground
uses synthetic data and its documentation search runs entirely in the browser.

## Local TLS rehearsal

Run `sh deploy/rehearse.sh` from the repository root with Docker Compose,
OpenSSL and uv available. See [Deployment and monitoring](docs/DEPLOYMENT.md)
for the disposable Keycloak setup, private metrics and Grafana dashboard.

## License

Dharana's original code, documentation and website assets are licensed
under the [Apache License, Version 2.0](LICENSE). Third-party components
retain their own licenses. The website build includes the project license
and third-party notices in `dist/LICENSE.txt` and `dist/THIRD-PARTY.txt`.
