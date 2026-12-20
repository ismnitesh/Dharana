# ADR-0005 — Tenant-scoped PostgreSQL writes and secret masking

- **Status** Accepted
- **Date** 2026-12-20
- **Decider** Nitesh Agrawal

## Context

Multiple clients can retry a write concurrently. An episode must belong to the
same owner as its project. Raw credentials must stay out of SQL parameters.

## Decision

Use SQLAlchemy 2.0 asyncio with asyncpg, PostgreSQL 16 and Alembic. Within the
caller's READ COMMITTED transaction, redact episode fields before issuing SQL,
hash the idempotency key and redacted body separately, and insert the episode
and audit event atomically. Use UUIDs supported by the MCP contract.
Enforce owner consistency with a composite foreign key. Unique indexes scope
each deduplication criterion to owner and project. On conflict, retrieve the
winning row in a new statement, preferring a matching key over matching content.

## Alternatives considered

1. A pre-insert lookup alone lets two concurrent transactions insert duplicates.
2. A database trigger could mask stored values but would receive raw credentials
   and leave them exposed to parameter logging.
3. Raw asyncpg queries reduce ORM dependencies but require separate schema
   definitions and drift checks for migrations.

## Consequences

- Identical masked bodies collapse even if their titles or original secrets differ.
  A duplicate does not register a second idempotency key on the original row.
- Conservative masking can hide benign values. Detection is heuristic and
  cannot identify arbitrary unlabeled secrets. Never log untrusted input.
- Project membership and unique indexes add write cost. CI exercises migration
  reversibility and concurrency. The gateway must supply verified identity and
  commit before acknowledging writes. Queue delivery belongs to Milestone 1.3.
