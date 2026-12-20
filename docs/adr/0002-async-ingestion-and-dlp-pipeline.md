# ADR-0002: Async Write-Side Extraction with Synchronous Durability and DLP Redaction

- **Status:** Accepted
- **Date:** 2026-12-20
- **Deciders:** Nitesh Agrawal

## Context
LLM-based structured entity extraction and graph conflict resolution typically take 2–6 seconds and can hit upstream 429 rate limits. Executing extraction synchronously inside `record_memory` causes slow tool UX and client timeouts across CLI and web/mobile MCP hosts. Additionally, coding agents occasionally include tokens or `.env` snippets in summaries.

## Decision
`record_memory` will perform deterministic DLP redaction, SHA-256 / `idempotency_key` deduplication, and synchronous PostgreSQL persistence (`status = 'queued'`), enqueue a job to Redis Streams, and return `episode_id` in under 250 ms. A separate concurrency-limited async worker performs `graphiti-core` extraction with exponential backoff and dead-letter queuing (`status = 'failed'`).

## Alternatives Considered
1. **Synchronous extraction in request handler:** Rejected due to multi-second latency, timeout risk in Gemini/CLI clients, and poor resilience to upstream LLM outages.
2. **In-process FastAPI `BackgroundTasks`:** Rejected because crashes or deploys drop in-flight jobs with no retry or DLQ visibility.

## Consequences
- **Positive:** Sub-250 ms write acks, zero data loss on LLM outages, and guaranteed secret scrubbing before any external LLM call.
- **Negative / Tradeoffs:** Eventual consistency of a few seconds before newly recorded facts appear in `search_memory` (mitigated by `get_project_timeline` reading directly from PostgreSQL).
