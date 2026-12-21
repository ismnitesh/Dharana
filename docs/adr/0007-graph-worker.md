# ADR-0007 — Graphiti ingestion, namespace encoding and worker recovery

- **Status** Accepted
- **Date** 2026-12-21
- **Decider** Nitesh Agrawal

## Context

Graphiti 1.0.1 rejects colons in group IDs. A verified JWT subject can
contain colons and other characters. Only project slugs have a fixed alphabet.
Redis delivery can be repeated after database or worker failures. Graphiti
interprets a supplied episode UUID as a lookup of an existing node.

## Decision

Use graphiti-core with its FalkorDB extra behind an internal adapter. Hash the
UTF-8 bytes of the exact server-derived `owner_id:project` namespace with SHA-256
and use the lowercase hexadecimal digest as both Graphiti group ID and FalkorDB
graph name. The project slug cannot contain a colon, so the last colon
unambiguously separates the inputs. Treat the digest as a routing key only.

Stage a redacted, XML-escaped episode under its PostgreSQL UUID. Only completed
episodes provide historical context. Save an indexed marker after Graphiti
finishes, before marking the PostgreSQL row indexed. Replays reuse that UUID
and skip completed graph work.

Consume Redis Streams under a bounded semaphore. Commit processing visibility
before taking a PostgreSQL project lock for extraction and status completion.
Use a transaction per project operation and acknowledge only after commit.
Finalize exhausted messages using a pending-entry check, DLQ append and
acknowledgement in one Redis script.

## Alternatives considered

1. Replacing punctuation with underscores can collapse distinct subjects into
   the same group. Reversible hex would expose subject data and enlarge keys.
2. A process-local lock cannot serialize competing workers across hosts.
3. Generating a new graph UUID per delivery makes retries ambiguous and
   loses direct provenance back to the stored episode.

## Consequences

- Graph queries must reuse the same namespace function. No existing production
  graph data needs migration. Changing this mapping later requires a migration.
- Each active extraction holds a database connection and project lock during
  inference. Size the worker and connection pool together.
- Delivery is at least once. A crash mid-graph-write can repeat extraction.
  Processing a delivery does not repair an episode never published to Redis.
- Graphiti's default provider receives redacted data when the worker runs.
  Integration tests use deterministic model responses and real graph storage.
- The adapter waits for the FalkorDB driver's internal index initialization
  task. Recheck that integration on Graphiti upgrades.
