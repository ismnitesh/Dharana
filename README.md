# Dharana

Centralized, bi-temporal memory and context service for AI agents, exposed as a remote **Model Context Protocol (MCP)** server over **Streamable HTTP** with **OAuth 2.1**.

## Why Dharana?

Engineering context gets trapped across terminal agents (`agy`, `codex`, Claude Code) and web/mobile chat sessions (Gemini). Dharana provides a single, authenticated memory layer so any connected agent can search resolved facts on demand instead of loading raw transcripts into context.

## Core Capabilities

- **Protocol-native remote MCP:** Single HTTPS `/mcp` endpoint (Streamable HTTP) with OAuth 2.1 Resource Server validation (RFC 9728 / RFC 8707).
- **Bi-temporal knowledge graph:** Tracks `valid_from` / `invalid_at` state transitions so outdated decisions are superseded without losing history.
- **Progressive disclosure:** Compact hybrid search (`search_memory`) paired with lazy episode retrieval (`get_episode`).
- **Write-side guardrails:** Secret redaction (DLP), SHA-256 deduplication, and async entity/fact reconciliation.

## Planned Stack

- **Gateway:** Python 3.12+, FastMCP (Official MCP Python SDK)
- **Auth:** OAuth 2.1 (CIMD + DCR / Manual Client Registration)
- **Storage:** PostgreSQL (episodes & audit) + `graphiti-core` (FalkorDB / Neo4j)
- **Observability:** OpenTelemetry, Prometheus, Loki, Grafana

## Status

🚧 **Phase 1 — In Development** (Secure MCP Core & OAuth 2.1 Gateway)
