# System Architecture — Dharana

## 1. High-Level Topology

```text
  [ agy ]   [ codex ]   [ Gemini Web/App ]   [ CI Webhooks ]
     \          |               /                  /
      +---------+--------------+------------------+
                |  HTTPS (TLS 1.3) + OAuth 2.1 Bearer JWT
                v
     +---------------------------------------------------+
     |  Edge Reverse Proxy (Nginx / Cloud Run LB)        |
     |  TLS, Rate Limits, Body Cap (64 KB), Host Check   |
     +---------------------------------------------------+
                |
                v
     +---------------------------------------------------+
     |  Dharana MCP Gateway (FastMCP / ASGI / Python)    |
     |  - /.well-known/oauth-protected-resource (RFC9728)|
     |  - POST/GET /mcp (Streamable HTTP JSON-RPC 2.0)   |
     |  - OAuth 2.1 TokenVerifier (JWKS, RFC8707 aud)    |
     |  - Zero-Trust Namespace Binder (sub -> owner_id)  |
     |  - Write-Side DLP Secret Redactor                 |
     |  - Hybrid Retrieval + Token Budget Guardrails     |
     +-------------------+-------------------------------+
                         |
          +--------------+--------------+
          |                             |
          v                             v
+-----------------------+    +---------------------------+
| PostgreSQL 16+        |    | Redis Streams (Job Queue) |
| - projects            |    +-------------+-------------+
| - episodes (redacted) |                  |
| - audit_events        |                  v
| - idempotency keys    |    +---------------------------+
+-----------------------+    | Async Extraction Worker   |
                             | - graphiti-core engine    |
                             | - Structured LLM output   |
                             | - Temporal reconciliation |
                             | - DLQ + backoff retries   |
                             +-------------+-------------+
                                           |
                                           v
                             +---------------------------+
                             | Bi-Temporal Graph DB      |
                             | FalkorDB (default local)  |
                             | or Neo4j 5.26+            |
                             +---------------------------+
```

---

## 2. Python Package Architecture (`src/dharana/`)

| Module | Responsibilities | Dependencies Allowed |
|---|---|---|
| `config.py` | `Settings(BaseSettings)` loaded from env vars; strict startup validation | `pydantic-settings` |
| `domain/models.py` | Pure Pydantic domain models (`Episode`, `FactSummary`, `SearchQuery`, `MemoryType`, `DomainError`) | `pydantic`, stdlib only |
| `auth/verifier.py` | JWKS fetch/cache, JWT signature/exp/`aud` (RFC 8707) validation, scope checks, `AuthenticatedPrincipal(owner_id, client_id, scopes)` | `PyJWT` / `authlib`, `httpx` |
| `auth/metadata.py` | RFC 9728 `/.well-known/oauth-protected-resource` response builder | `config` |
| `dlp/redactor.py` | Deterministic regex + Shannon entropy redaction for AWS keys, JWTs, PEM blocks, GitHub PATs, generic `secret=`/`.env` tokens | stdlib / `re` |
| `db/models.py` | SQLAlchemy 2.0 async ORM tables + indexes | `sqlalchemy` |
| `db/repositories.py` | Owner-scoped CRUD (`owner_id` mandatory on every method signature) | `db.models`, `domain` |
| `queue/streams.py` | Producer/consumer abstraction over Redis Streams with DLQ & idempotent ack | `redis.asyncio` |
| `graph/ontology.py` | Prescribed Pydantic entity models for `graphiti-core` (`Project`, `ComponentOrService`, `FileArtifact`, `Decision`, `IncidentOrBug`, `CommandOrRunbook`, `Dependency`) | `pydantic` |
| `graph/engine.py` | Thin adapter over `graphiti-core` enforcing `group_id = sha256(utf8(owner_id + ":" + project_slug)).hexdigest()` and prompt-injection XML framing | `graphiti-core`, `graph.ontology` |
| `retrieval/service.py` | Hybrid search (vector + BM25 + graph), temporal `as_of` filtering, RRF fusion, and hard token-budget truncation | `graph.engine`, `db.repositories` |
| `worker/runner.py` | Concurrency-bounded (`asyncio.Semaphore`) worker consuming Redis Streams, updating Postgres `episodes.status`, and routing exhausted retries to DLQ | `queue`, `graph.engine`, `db.repositories` |
| `mcp/server.py` | FastMCP server exposing the 5-tool contract with `ToolAnnotations`, `TransportSecuritySettings`, and structured error mapping | `mcp`, `auth`, `dlp`, `retrieval`, `db`, `queue` |
| `observability/` | OpenTelemetry tracing, Prometheus metrics, structured JSON logging (explicitly scrubbing tokens and raw content) | `prometheus_client`, `structlog` |

---

## 3. PostgreSQL Schema (Baseline)

```sql
CREATE TABLE projects (
    id          UUID PRIMARY KEY,
    owner_id    TEXT NOT NULL,
    slug        TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (owner_id, slug),
    UNIQUE (owner_id, id)
);

CREATE TABLE episodes (
    id                   TEXT PRIMARY KEY,          -- UUID string
    owner_id             TEXT NOT NULL,
    project_id           UUID NOT NULL,
    title                TEXT NOT NULL,
    raw_content_redacted TEXT NOT NULL,
    content_sha256       TEXT NOT NULL,
    memory_type          TEXT NOT NULL,
    source_agent         TEXT NOT NULL DEFAULT 'unknown',
    tags                 JSONB NOT NULL DEFAULT '[]'::jsonb,
    idempotency_key      TEXT, -- SHA-256 digest
    redactions_applied   INTEGER NOT NULL DEFAULT 0,
    status               TEXT NOT NULL DEFAULT 'queued', -- queued | processing | indexed | failed
    error_message        TEXT,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at         TIMESTAMPTZ,
    FOREIGN KEY (owner_id, project_id) REFERENCES projects(owner_id, id) ON DELETE CASCADE,
    UNIQUE (owner_id, project_id, idempotency_key)
);

CREATE INDEX idx_episodes_owner_project_created
    ON episodes (owner_id, project_id, created_at DESC);

CREATE UNIQUE INDEX idx_episodes_dedup
    ON episodes (owner_id, project_id, content_sha256);

CREATE TABLE audit_events (
    id              BIGSERIAL PRIMARY KEY,
    owner_id        TEXT NOT NULL,
    actor_client_id TEXT NOT NULL,
    tool_name       TEXT NOT NULL,
    resource_id     TEXT,
    invalid_at      TIMESTAMPTZ,
    reason_redacted TEXT,
    latency_ms      INTEGER NOT NULL,
    status_code     TEXT NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX uq_manual_fact ON audit_events (owner_id, resource_id)
    WHERE tool_name = 'invalidate_fact';

CREATE INDEX idx_audit_events_owner_created
    ON audit_events (owner_id, created_at DESC);
```

---

## 4. Write & Read Data Flows

### Write Path (`record_memory`)
1. Gateway validates OAuth 2.1 token (`aud`, `exp`, `dharana:write` scope) and derives `owner_id = claims["sub"]`.
2. Validate slug, content length (<= 12 KB), and `memory_type`.
3. Mask content, title, source agent and each tag before SQL. Count all replacements and hash the optional idempotency key. See [ADR-0005](adr/0005-postgres-dlp.md).
4. Compute `content_sha256` on `redacted_content`. Check `(owner_id, project_id, idempotency_key)` and `(owner_id, project_id, content_sha256)` for deduplication.
5. Persist episode row (`status = 'queued'`) in PostgreSQL and append job message to Redis Stream `dharana:ingest`.
6. Return `{ episode_id, status: "queued", redactions_applied }` (< 250 ms).
7. Async worker wraps content in `<untrusted_episode_data>` delimiters, executes `graphiti-core` extraction with `group_id = sha256(utf8(owner_id + ":" + project_slug)).hexdigest()`, reconciles contradictions (`invalid_at`), and marks episode `indexed`.

### Read Path (`search_memory` -> `get_episode`)
1. Gateway validates OAuth 2.1 token (`dharana:read` scope) and derives `owner_id`.
2. Resolve allowed `group_id` scope(s) strictly belonging to `owner_id`.
3. Run hybrid graph/BM25/vector search with temporal filter (`invalid_at IS NULL` by default, or `valid_at <= as_of < invalid_at`).
4. Enforce hard token ceiling (2,500 tokens), attach provenance (`episode_id`, `source_agent`, `valid_from`), and return compact results.
5. Client optionally calls `get_episode(episode_id)` which performs an owner-scoped primary-key lookup in PostgreSQL (hard ceiling 4,000 tokens).

---

## 5. Local Development Stack (`docker-compose.yml`)
- `postgres`: `postgres:16-alpine` (episodes, projects, audit)
- `redis`: `redis:7-alpine` (ingestion stream + DLQ)
- `falkordb`: `falkordb/falkordb:latest` (lightweight bi-temporal graph backend)
- `keycloak` (optional profile `auth`): local OAuth 2.1 IdP for full end-to-end PKCE/RFC 8707 testing
- `dharana-gateway` & `dharana-worker`: run locally via `uv run` during rapid dev or containerized for integration parity

## Bootstrap settings

`Settings()` reads required environment variables. For local development,
`Settings(_env_file=".env")` also loads the Compose file's environment values.
Environment variables take precedence. Use the example file as a template.

| Variable | Type | Local service |
|---|---|---|
| DHARANA_POSTGRES_URL | PostgresDsn | PostgreSQL on 127.0.0.1:5432 |
| DHARANA_REDIS_URL | RedisDsn | Redis Streams on 127.0.0.1:6379 |
| DHARANA_FALKORDB_URL | RedisDsn | FalkorDB on 127.0.0.1:6380 |

Compose binds published ports to loopback. The local PostgreSQL URL expands
`POSTGRES_PASSWORD` from the same file. Never log settings dumps or raw
validation errors. See [ADR-0004](adr/0004-bootstrap-tooling.md).

## Milestone 1.3 gateway

The ASGI factory in `src/dharana/app.py` owns the HTTP client, Redis client,
SQLAlchemy pool and FastMCP session manager lifespan. The transport is
stateless. Host, Origin, a 64 KiB body cap and bearer authorization precede
tool dispatch. See [ADR-0006](adr/0006-mcp-gateway.md).

- Public GET routes serve liveness at `/healthz`, database and Redis readiness
  at `/readyz` and OAuth resource discovery at both
  `/.well-known/oauth-protected-resource` and its `/mcp` suffix.
- `record_memory` commits before publishing to `dharana:ingest`. Redis stores
  the returned stream ID by episode ID in `dharana:published`. Retry the same
  request on UNAVAILABLE to recover an interrupted publish. Retain the hash
  with the stream. It grows by one field per distinct episode.
- `get_episode` estimates four UTF-8 bytes per token across the serialized
  MCP result, including its text and structured copies. It truncates content
  at a Unicode boundary and omits oversized optional metadata if necessary.
- `get_project_timeline` returns an episodes array ordered newest first.
  Owner, slug, inclusive time bounds and optional types apply before LIMIT.


## Milestone 2.1 extraction

The worker reads `dharana:ingest` as a member of `dharana:workers`. It claims
idle deliveries after five minutes and uses the stored episode and its
owner-scoped project to build graph input. Unknown or mismatched references
are acknowledged without extraction. Each worker polls at most its configured
concurrency per batch. Project row locks serialize work for a single project.

Each attempt has a 60-second timeout. Failures retry after one and two seconds.
On the third failure the worker commits a generic error, then records only
message ID, subject, episode ID and reason in `dharana:ingest:dlq` before ACK.
Infrastructure failures leave unacknowledged jobs reclaimable after restart.
Use the same [group mapping](adr/0007-graph-worker.md) for every read.

## Milestone 2.2 retrieval

`retrieval/service.py` enumerates indexed projects owned by the subject.
`graph/search.py` runs up to three searches per project concurrently.
Each supplies at most 60 candidates. Rank full-text hits with BM25 over the
candidate pool. Traverse two hops from up to eight matching entities.
Share one optional query embedding across projects. Fuse per-project ranks
with 1 / (60 + rank), then order by score and fact ID across projects.
Verify indexed episode provenance and memory type in PostgreSQL and apply
half-open time intervals. The gateway budgets both MCP result copies together.

Migration 0002 adds the cutoff and redacted reason to the audit table.
The first manual invalidation commits under the project lock. A separate
conditional graph update can only shorten validity. Reads apply the earlier
of both cutoffs even if the graph update failed. Retry the same request to
repair a missed update. See [ADR-0009](adr/0009-hybrid-retrieval.md).

## Milestone 3.1 gateway deployment

The multi-stage image runs one Uvicorn process as UID 10001. Nginx terminates
TLS 1.3 and forwards only resource discovery, health, readiness and MCP.
PostgreSQL migrations run separately before serving requests. The same image
can run the worker with a separate command and separate model credentials.
The disposable [rehearsal](DEPLOYMENT.md) intentionally excludes the worker.

`observability.py` provides an app-local prometheus-client registry and JSON
events. Measure tool time from dispatch through structured result construction,
including validation errors. The HTTP counter covers requests reaching gateway
middleware, excluding earlier edge or body-limit rejections. Collect on
loopback within the same network namespace. See [ADR-0010](adr/0010-deployment-observability.md).

## Proposed Mumbai validation host

The [on-demand pilot](adr/0015-on-demand-ec2.md) places the TLS proxy,
gateway, worker, Keycloak, PostgreSQL 16, Redis 7 and FalkorDB on one EC2
host. Keep PostgreSQL data for Dharana and Keycloak in separate databases.
Persist both databases, Redis with append-only logging and FalkorDB
snapshots on encrypted EBS. Back up identity and application state together
off the host. The service is unavailable between sessions.

The public resource remains `https://dharana.niteshagrawal.net/mcp`.
Only the proxy accepts public connections. The [session controls](DEPLOYMENT.md#on-demand-mumbai-pilot)
must handle address changes without changing the OAuth audience.

## Local CLI trial

The [offline trial](adr/0012-local-clients.md) adds a stdio adapter in the
gateway container and a dedicated verbatim indexer in a separate worker.
Only the test Compose overlay mounts these files. The shared service account
is limited to this private stack. Never attach its stores to a live worker.

The local adapter returns a [method-not-found response](adr/0013-local-discovery.md)
for server/discover so clients can retry with initialize.
