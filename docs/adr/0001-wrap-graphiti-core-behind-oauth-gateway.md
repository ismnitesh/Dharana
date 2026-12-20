# ADR-0001: Wrap `graphiti-core` Behind a Custom Authenticated MCP Gateway

- **Status:** Accepted
- **Date:** 2026-12-20
- **Deciders:** Nitesh Agrawal

## Context
Dharana needs a bi-temporal knowledge graph capable of extracting entities/facts and invalidating superseded facts over time. `getzep/graphiti` provides both a Python core library (`graphiti-core`) and a reference MCP server. However, the reference MCP server omits caller authentication, trusts caller-supplied `group_id` values directly, and passes raw text straight into extraction prompts.

## Decision
Embed `graphiti-core` strictly as an internal Python domain engine inside Dharana's async worker and retrieval service, fronted by a custom FastMCP Streamable HTTP gateway that owns OAuth 2.1 validation, server-derived `owner_id` namespace binding, write-side DLP redaction, and token-budget guardrails.

## Alternatives Considered
1. **Deploy Graphiti's reference MCP server behind an OAuth proxy:** Rejected because an outer proxy cannot enforce per-tenant `group_id` rewriting on JSON-RPC tool arguments, write-side DLP redaction, or custom progressive-disclosure schemas.
2. **Build bi-temporal graph extraction from scratch on PostgreSQL + `pgvector`:** Rejected for MVP because entity resolution and bi-temporal edge invalidation are non-trivial and already battle-tested in `graphiti-core`.

## Consequences
- **Positive:** Production-grade security boundary without reinventing temporal graph reconciliation.
- **Negative / Tradeoffs:** Must track `graphiti-core` API updates and maintain a clean adapter layer (`src/dharana/graph/engine.py`) so the graph engine remains swappable.
