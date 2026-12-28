# Dharana

Dharana lets AI agents save a project decision, check its source and look up
what was true on an earlier date. Five Model Context Protocol (MCP) tools
share memory across sessions under one authenticated identity.

**Local preview.** Hosted signup is closed. Try the full tool sequence
without a model key or CLI account. For a browser simulation with invented
data, see the [static playground setup](website/README.md).

## Offline CLI trial

Use a trusted checkout with Docker Desktop, OpenSSL 3 and uv. Run from the
repository root. First setup may download images and locked packages.
The private stack publishes no ports and needs no model keys or .env file.

```sh
uv sync --locked
sh scripts/local.sh up
sh scripts/local.sh check
```

The check uses two MCP SDK sessions. It writes synthetic episodes, tests all
five tools and verifies historical results after explicit invalidation.
Look for `PASS trial-… both directions, five tools, DLP and historical retrieval`.
Save the printed `trial-…` ID. To check persistence, replace `TRIAL_ID` below
with that ID. The second check should report `retained timeline and history`.

```sh
sh scripts/local.sh down
sh scripts/local.sh up
sh scripts/local.sh check TRIAL_ID
sh scripts/local.sh down
```

Run `sh scripts/local.sh status` to inspect services. Shutdown preserves
named volumes and the local identity in `~/.local/share/dharana-local`.
Keep them private and together. Run `up` again before connecting clients.

## What happens to the data?

- **Browser playground.** The simulator runs on invented examples in your
  browser. It makes no MCP calls.
- **Offline trial.** The gateway masks detected secrets before PostgreSQL
  storage. Redis queues references. A local worker indexes redacted text
  in FalkorDB for keyword search. No model calls, embeddings, automatic
  contradiction detection or interactive OAuth are involved.
- **External services.** A connected CLI may forward results to its own
  model provider. The optional [extraction worker](#run-the-extraction-worker)
  sends redacted data to a provider and can incur charges. Redaction can miss
  sensitive data. Use synthetic examples throughout.

## Client compatibility

| Client | Local trial | Hosted gateway |
|---|---|---|
| Codex CLI | Verified via local bridge | Unverified |
| agy | Verified via local bridge | Unverified |
| Claude Code | Unverified | Unverified |
| Gemini Web and Apps | No local bridge tested | Unverified |

The maintainer [verified both handoff directions](docs/ROADMAP.md) on
2026-12-22. The automated check uses SDK sessions. It does not launch CLIs.

### Connect Codex and agy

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

### Replay a correction

Start fresh sessions with Docker running. Both clients can read and write
the same test account. Use a fresh project slug for each run.

1. Ask Codex to call `record_memory` in `billing-demo` with title
   `Billing database`, memory_type `decision`, source_agent `codex` and
   content `Billing uses SQLite.`
2. Ask agy to call `get_project_timeline` and `get_episode` for that entry.
   Wait for `indexed`, then call `search_memory` for `Billing`. Save the
   returned `fact_id` and the current UTC time before making the correction.
3. Ask agy to call `invalidate_fact` with that ID and reason `Migrated to PostgreSQL`.
   Call `record_memory` in the same project with memory_type `decision`, source_agent `agy`, title
   `Billing migration` and content `Billing uses PostgreSQL.`
4. Once indexed, ask Codex to search for `Billing` again. Expect PostgreSQL.
   Repeat with `as_of` set to the saved RFC 3339 time (for example,
   `2026-12-22T10:00:00Z` if that was your actual check time). Expect SQLite.
   Invalidation preserves the source episode and its history.

See [local client design](docs/adr/0012-local-clients.md). Stop with
`sh scripts/local.sh down`. Rerun `up` to renew the certificate before
its 30-day expiry. To disconnect, run `codex mcp remove dharana-local` and
`agy mcp remove dharana-local` before moving or switching this checkout.

## Working on Dharana

See [Contributing](CONTRIBUTING.md) and [private security reporting](SECURITY.md). Start with the [documentation index](docs/README.md) and [engineering rules](AGENTS.md).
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

For a separate development stack with local storage, copy `.env.example` to `.env` on first use and replace
the password placeholder with a URL-safe local password. Keep the file private.
Run `docker compose up -d` and use `docker compose down` to stop the services.
The standalone `docker-compose` command works too. Named volumes retain data.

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

Without the test URL, PostgreSQL tests skip. The [CI workflow](.github/workflows/ci.yml)
checks migrations and runs pytest with PostgreSQL 16, Redis 7 and FalkorDB.
Ruff, mypy, Compose validation, Gitleaks directory and history scans, and
website audit, build and tests also run on pushes and pull requests. Live
provider quality and hosted client handoffs remain unverified.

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
