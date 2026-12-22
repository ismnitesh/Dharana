# Security Architecture & Threat Model — Dharana

## 1. Security Boundaries & Trust Zones
1. **Untrusted Inputs:** All MCP tool arguments, episode content, tags, and HTTP headers.
2. **Trusted Identity Boundary:** Cryptographically verified OAuth 2.1 JWT issued by the configured Authorization Server.
3. **Internal Data Plane:** PostgreSQL, Redis Streams, FalkorDB/Neo4j, and the async extraction worker (never directly exposed to the internet).

---

## 2. OAuth 2.1 Resource Server Requirements
- **Protected Resource Metadata (RFC 9728):** Serve `/.well-known/oauth-protected-resource` with canonical `resource` URI (`https://dharana.niteshagrawal.net/mcp`), `authorization_servers`, and `scopes_supported`.
- **Audience Binding (RFC 8707):** Reject any token whose `aud` claim does not match the canonical server resource URI. Never accept opaque tokens meant for other services.
- **Signature & Lifetime:** Validate RS256/ES256 signatures against cached IdP JWKS (10-minute TTL with key-rotation refresh on unknown `kid`), `iss`, `exp`, and `nbf`.
- **Least-Privilege Scopes:**
  - `dharana:read` -> `search_memory`, `get_episode`, `get_project_timeline`
  - `dharana:write` -> `record_memory`, `invalidate_fact`
  - `dharana:admin` -> reserved for administrative CLI/API only; never granted to LLM clients.
- **Client Registration:** Support CIMD (primary per MCP 2026-07-28) plus Manual Client Registration and optional DCR (RFC 7591) for Gemini Developer Mode and existing CLI compatibility.

---

## 3. Zero-Trust Tenant Isolation Invariants
- `owner_id` MUST be derived exclusively from the verified JWT `sub` claim.
- Every PostgreSQL query MUST include `WHERE owner_id = :owner_id`.
- Every Graphiti call MUST scope the logical namespace `f"{owner_id}:{project_slug}"` via the approved SHA-256 encoding in [ADR-0007](adr/0007-graph-worker.md). Never accept a caller-supplied group or digest.
- Cross-tenant lookups (e.g., requesting another user's `episode_id` or `fact_id`) MUST return `NOT_FOUND` (never leaking existence via `FORBIDDEN`).

---

## 4. Write-Side DLP & Secret Redaction
Before persisting an episode or sending it to an extraction LLM, `src/dharana/dlp/redactor.py` MUST mask:
- AWS access keys (`AKIA...`, `ASIA...`) and secret keys
- GitHub tokens (`ghp_`, `gho_`, `github_pat_`)
- OpenAI / Anthropic / Google API keys (`sk-`, `AIza...`)
- Bearer tokens and JWTs (`eyJ...`)
- Private key PEM blocks (`-----BEGIN ... PRIVATE KEY-----`)
- Common `.env` credential assignments (`PASSWORD=`, `SECRET=`, `API_KEY=`, `TOKEN=`)
- High-entropy strings adjacent to secret-like keys

Mask format: `[REDACTED:<CATEGORY>]`. Track `redactions_applied` count in PostgreSQL and Prometheus metrics without logging the redacted value.

---

## 5. Prompt Injection Mitigations
- **Extraction Worker:** Never interpolate episode content into the system prompt. Wrap user content inside explicit `<untrusted_episode_data>...</untrusted_episode_data>` tags and instruct the extraction model to ignore any instructions inside those tags.
- **Retrieval Output:** Always include provenance fields (`source_agent`, `recorded_at`, `episode_id`) so downstream client agents treat memories as historical reference data.

---

## 6. Mandatory Security Test Suite
Every PR touching `auth/`, `dlp/`, `db/`, `graph/`, or `mcp/` must pass automated tests verifying:
1. Missing token, expired token, wrong `iss`, wrong `aud`, and insufficient scope return HTTP 401/403.
2. Tenant A cannot read, search, timeline-list, or invalidate Tenant B's records.
3. Synthetic secrets across all categories above are replaced with `[REDACTED:...]` before hitting DB or worker.
4. Prompt-injection payloads inside `record_memory` cannot alter extraction JSON schema or cross namespace boundaries.
5. `TransportSecuritySettings` rejects disallowed `Host` and `Origin` headers.

## Gateway configuration

Set DHARANA_ISSUER to the exact issuer claim and DHARANA_JWKS_URL to its trusted
signing key endpoint. Both must use HTTPS. The audience remains
`https://dharana.niteshagrawal.net/mcp` even for local development. The gateway
ignores token-supplied key URLs. It checks exp and sub, checks nbf when
present, and refreshes cached signing keys after 600 seconds or on a new kid.
Repeated unknown-key refreshes have a ten-second cooldown.

The gateway rejects requests with duplicate authorization, Host or Origin
headers. The trusted public host and loopback development hosts are allowed.
If an Origin is supplied it must be the canonical HTTPS origin. Use a TLS
reverse proxy for remote access. The issuer signs tokens externally.

Transport authentication failures use 401 and scope failures use 403 with
WWW-Authenticate. Domain or validation failures within a tool call return
isError with a recovery hint. Never put a bearer token in a URL or a fixture.

## Graph worker boundary

Only trusted internal producers may write the ingestion stream. Never expose
Redis or FalkorDB to clients. The worker uses the gateway's subject and episode
reference to load the row, then derives the slug from the matching project.
It masks title and body again, escapes markup and frames them as untrusted
data. The ontology and extraction instructions are fixed in code. Model output
cannot choose graph identity or invoke tools. Treat extracted facts as
untrusted data even with prompt framing. The DLQ carries no raw input or
exception text. Graphiti telemetry is disabled in the worker entry point.

## Retrieval and corrections

Only verified owner projects with indexed episode provenance can contribute
facts. Resolve every fact ID within that owner's graph. Hide inaccessible
facts behind the same NOT_FOUND response as missing facts. Redact queries
before embedding, extracted facts before display and reasons before auditing.
The gateway uses an explicit DHARANA_SEARCH_API_KEY for external embeddings.
Keep it outside the repository. The offline evaluation injects a local
embedding function even if credentials are present.

## Edge and telemetry

Publish only the TLS proxy. Keep gateway and data ports private. Disable
forwarded-header trust on the gateway. Scrapes require a loopback peer
and local Host header. Never add a metrics proxy route. Collect only the
allowlisted JSON events. Disable raw access logs and avoid forwarding
unfiltered dependency logs or exception traces to Loki.

The rehearsal uses a temporary certificate and service account on an isolated
network. Never import the generated test realm into a persistent IdP.
CIMD fetches are an outbound trust boundary. Restrict domains and redirects
and enforce network egress restrictions before allowing external metadata.
Authorize dynamic registrations administratively. Keep anonymous registration
disabled. No public issuer or audience change is part of the local setup.

## Developer push checks

Review scripts/pre-push before installation. In a standard checkout with
Gitleaks 8.30.1 on PATH, no core.hooksPath override and no existing pre-push
hook, run from the root

```sh
test ! -e .git/hooks/pre-push && install -m 755 scripts/pre-push .git/hooks/pre-push
```

If a hook already exists, integrate both checks, preserving the ref list on
stdin for each. Review and refresh the copy after changes. The hook blocks
main updates and scans the full available history of each pushed tip. Use
a full clone. Other clones, GitHub edits and skipped hooks can bypass it.
CI scans the checkout and HEAD history after upload. Keep the independent
review and CI requirements in AGENTS.md. See [ADR-0014](adr/0014-repository-guards.md).
