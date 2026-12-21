# ADR-0009 — Scoped hybrid retrieval and audited fact invalidation

- **Status** Accepted
- **Date** 2026-12-21
- **Decider** Nitesh Agrawal

## Context

Search must combine three ranking signals, respect historical intervals and return
provenance without exposing another tenant's graph. Manual invalidation affects
PostgreSQL and FalkorDB, which cannot share a transaction.

## Decision

Resolve project slugs from owner-scoped PostgreSQL queries. Use ADR-0007 graph
partitions. Run Graphiti keyword, vector and entity-seeded traversal searches
concurrently. Fuse ranks per project with reciprocal rank fusion and compare
scores across projects. Query embedding uses the worker's model and a separate
opt-in credential. Without it, use keyword and traversal only. Redact before
sending a query to the embedding provider.

A fact reference combines a project slug and graph edge UUID. Verify the project
and the edge's indexed episode provenance under the authenticated owner.
Serialize invalidation against ingestion using the project lock. Persist a
redacted reason and cutoff in the owner-scoped audit record before projecting
the cutoff into FalkorDB. Read the earliest graph or audit cutoff. Retrying a
manual invalidation reuses the original event and repairs a missed projection.

## Alternatives considered

1. Writing the graph first risks an unaudited change on SQL failure.
2. A client-supplied graph identifier would let callers choose tenant routing.
3. Combining raw similarity scores assumes that unrelated relevance scales
   are comparable. Rank fusion only needs each method's ordering.

## Consequences

The audit event is durable even if the graph is offline during projection.
Retry to converge both stores. Results are bounded to the retrieved candidate
pool. Each project incurs separate lookups, and embedding latency depends on
the provider. CI uses synthetic embeddings to measure local retrieval only.
