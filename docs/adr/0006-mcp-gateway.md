# ADR-0006 — Authenticated stateless MCP gateway and Redis delivery

- **Status** Accepted
- **Date** 2026-12-21
- **Decider** Nitesh Agrawal

## Context

Milestone 1.3 must bind every request to the verified subject, return HTTP
scope challenges before dispatch and keep malformed arguments out of SDK
validation logs. Writes touch PostgreSQL and Redis, which commit independently.

## Decision

Use the official MCP Python SDK 1.30 series or later 1.x with FastMCP,
Starlette and Uvicorn. Use stateless Streamable HTTP and JSON responses.
Validate the envelope and scopes at the HTTP boundary, then check scopes
again before executing strict Pydantic tool models. Return CallToolResult
for both success and actionable errors. The SDK runtime accepts this result
although its FastMCP override type omits it. Cover dispatch with HTTP tests.

HTTPX fetches signing keys only from the configured HTTPS endpoint.
PyJWT with cryptography verifies issuer, resource audience, signature and
token lifetime. The authenticated principal lives on one request.

Commit the redacted episode and audit entry before publishing only owner and
episode IDs through redis.asyncio. Use a Redis script to check and record the
episode ID atomically with stream publication. Repeating the same request
after a failed enqueue reuses the PostgreSQL row and retries delivery.

## Alternatives considered

1. A single required scope for the whole SDK app would either exclude
   read-only clients or allow writes without a write-scope challenge.
2. Publishing before commit allows a consumer to observe missing rows.
3. A transactional outbox would support autonomous reconciliation after crashes
   but requires another schema and dispatcher. Revisit with the worker.

## Consequences

- No per-client session state. Clients authenticate each request. Key refresh
  on unknown IDs is throttled for ten seconds to limit repeated requests.
- Queued rows can remain unpublished after a crash until retried. There is
  no cross-store atomicity guarantee. The worker must be idempotent and handle
  reconciliation and retention of publication receipts before production.
- SQL and Redis connectivity determine readiness. Discovery remains public
  during identity provider outages. Invalid or unverifiable credentials fail closed.
