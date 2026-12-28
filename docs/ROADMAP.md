# Implementation Roadmap — Dharana

Codex and human contributors should implement milestones sequentially. Each milestone must meet its **Exit Criteria** before advancing.

---

## Phase 1: Secure MCP Core & Durable Ingestion (Weeks 1–2)

### Milestone 1.1 — Project Bootstrap & Quality Gates
- [x] Initialize `pyproject.toml` (`uv`, Python 3.12+, `ruff`, `mypy --strict`, `pytest`, `pytest-asyncio`)
- [x] Create `src/dharana/` package skeleton and `config.py` (`pydantic-settings`)
- [x] Add `docker-compose.yml` (PostgreSQL 16, Redis 7, FalkorDB) and `.env.example`
- [x] Run [CI](../.github/workflows/ci.yml) on pushes and pull requests.
  - `python` checks Ruff, mypy, migrations, pytest with PostgreSQL 16,
    Redis 7 and FalkorDB, and Compose configuration.
  - `secrets` scans files and Git history with Gitleaks.
  - `website` installs locked packages on Node 26, audits dependencies,
    checks TypeScript, builds the static site and runs Node tests.
  Live model calls and real client handoffs require separate verification.
- **Exit Criteria:** `uv sync && uv run ruff check . && uv run mypy src tests && uv run pytest tests/unit` all pass cleanly.

### Milestone 1.2 — PostgreSQL Persistence & DLP Redactor
- [x] Implement `src/dharana/dlp/redactor.py` with regex + entropy secret detection and unit test suite covering AWS keys, GitHub PATs, JWTs, PEM blocks, and `.env` assignments
- [x] Implement SQLAlchemy 2.0 async models (`projects`, `episodes`, `audit_events`) + initial Alembic migration
- [x] Implement owner-scoped repositories (`src/dharana/db/repositories.py`) with deduplication (`idempotency_key` + `content_sha256`)
- **Exit Criteria:** Unit + Postgres integration tests verify tenant A cannot read tenant B's episodes and secrets are masked before DB write.

### Milestone 1.3 — OAuth 2.1 Resource Server & FastMCP Gateway
- [x] Implement `src/dharana/auth/verifier.py` (JWKS cache, `exp`, `iss`, RFC 8707 `aud`, scope enforcement)
- [x] Expose `/.well-known/oauth-protected-resource` (RFC 9728) and `/healthz` + `/readyz`
- [x] Build FastMCP Streamable HTTP gateway (`/mcp`) with `TransportSecuritySettings`, `ToolAnnotations`, and structured error mapping
- [x] Wire `record_memory`, `get_episode`, and `get_project_timeline` end-to-end (with Redis Streams enqueue)
- **Exit Criteria:** Passes `npx @modelcontextprotocol/inspector`; rejects invalid `aud`, expired tokens, and missing scopes with 401/403; `record_memory` acknowledges in < 250 ms.

---

## Phase 2: Bi-Temporal Brain & Hybrid Retrieval (Weeks 3–4)

### Milestone 2.1 — Async Worker & `graphiti-core` Engine
- [x] Define prescribed engineering ontology in `src/dharana/graph/ontology.py`
- [x] Wrap `graphiti-core` in `src/dharana/graph/engine.py` with strict `owner_id:project` binding via [ADR-0007](adr/0007-graph-worker.md) and `<untrusted_episode_data>` prompt-injection framing
- [x] Implement Redis Streams worker (`src/dharana/worker/runner.py`) with `SEMAPHORE_LIMIT`, retry backoff, status transitions (`queued -> processing -> indexed | failed`), and DLQ
- **Exit Criteria:** Submitting two contradictory episodes invalidates the older graph edge (`invalid_at` populated) without deleting historical provenance.

### Milestone 2.2 — Hybrid Retrieval, Temporal Queries & Invalidation
- [x] Implement `search_memory` with parallel vector + BM25 + graph traversal, RRF ranking, `as_of` temporal filtering, and 2,500-token ceiling
- [x] Implement `invalidate_fact` with owner verification and audit logging
- [x] Build `tests/evals/` benchmark harness (50+ multi-session engineering episodes)
- **Exit Criteria:** `search_memory` p95 < 400 ms; Recall@5 > 85%; temporal accuracy > 95%; avg retrieved context < 800 tokens.

---

## Phase 3: Multi-Agent & Gemini Web/App Rollout (Week 5)

### Milestone 3.1 — Deployment & Observability
- [x] Add production `Dockerfile` (multi-stage, non-root user) and Nginx reverse proxy config with TLS 1.3 for `dharana.niteshagrawal.net`
- [x] Configure Keycloak / IdP with RFC 8707 resource indicators, CIMD, and DCR/Manual Client Registration
- [x] Expose `/metrics` (Prometheus) and structured JSON logs (Loki-ready) + Grafana dashboard JSON
- Local verification used a [disposable TLS rehearsal](DEPLOYMENT.md), manual
  client registration, PKCE initiation, CIMD discovery and signed tool calls.
  Public client metadata fetch, live deployment and onboarding are deferred.
- **Exit Criteria:** Live HTTPS endpoint passes OAuth 2.1 discovery and end-to-end tool calls over TLS.

### Milestone 3.1.1 — Production readiness and security hardening

- [x] Patch the website selector dependency and run a clean build and audit.
- [x] Check concurrent tenant isolation and duplicate writes on disposable storage.
- [x] Restore SQL, queue and graph snapshots and verify signed reads after restart.
- [x] Prepare a synthetic opt-in model test. Paid execution is deferred.
- [x] Compare hosting costs and document the [release checklist](READINESS.md).
- [x] Verify default branch alerts after merge. All three css-what alerts
  were fixed as of 2026-12-22.
- [x] Measure [local gateway load](benchmarks/2026-12-22-local-load.md) and
  [offline worker recovery](benchmarks/2026-12-22-offline-endurance.md).
- [ ] Verify live provider quality and production capacity before live rollout.

### Milestone 3.1.2 — Offline local client testing

- [x] Keep local identity, queue, episodes and graph across container recreation.
- [x] Exercise all five tools across two SDK sessions with no provider calls.
- [x] Document [manual CLI registration](../README.md#offline-cli-trial).
- [x] Confirm a handoff in real Codex and agy sessions in both directions
  (maintainer verified on 2026-12-22).

### Milestone 3.1.3 — On-demand AWS validation

- [x] Document the [Mumbai pilot](adr/0015-on-demand-ec2.md) and
  [monthly budget](READINESS.md#on-demand-pilot-budget).
- [ ] Approve infrastructure costs, DNS, identity and backup arrangements.
- [ ] Implement and test [session controls](DEPLOYMENT.md#on-demand-mumbai-pilot)
  and the dedicated persistent stack. Verify the two-hour timer and budget alert.
- [ ] Validate TLS, OAuth, signed tool calls, queue recovery, manual and
  timed stops, restart persistence, isolated restore and billed usage.
- **Exit criteria:** Demonstrate retrieval of the same synthetic records
  after restart, reconcile outstanding jobs and confirm stopped state.
  Live provider and production rollout checks remain separate.

### Milestone 3.2 — Client Onboarding
- [ ] After hosted access is approved, register and verify remote Codex and agy.
- [ ] Connect and validate all 5 tools in Gemini Apps Developer Mode (`gemini.google.com/devmode`), confirming read-only badges and write confirmation cards
- [ ] Verify end-to-end terminal-to-Gemini-Web recall and cross-agent handoff
- **Exit Criteria:** Live demo of `agy`/`codex` recording a memory and Gemini Web retrieving it with zero manual copying.

---

## Phase 4: Hardening & Ecosystem Expansion (Weeks 6+)
- [ ] GitHub PR/merge webhook ingestion endpoint (OAuth Client Credentials)
- [ ] Automated eval harness regression check in GitHub Actions
- [ ] Optional multi-user shared workspace ACLs (`workspace_memberships`)
