# ADR-0003: OAuth 2.1 Resource Server with CIMD Primary and DCR/Manual Fallback

- **Status:** Accepted
- **Date:** 2026-12-20
- **Deciders:** Nitesh Agrawal

## Context
Dharana must authenticate diverse remote MCP clients—OpenAI Codex CLI, Antigravity CLI (`agy`), Claude Code, and Gemini Web/Mobile via Connected Apps / Developer Mode—over public HTTPS without static shared API keys.

## Decision
Implement Dharana strictly as an OAuth 2.1 Resource Server exposing Protected Resource Metadata (RFC 9728) and enforcing Resource Indicator audience validation (RFC 8707). Delegate token issuance to a dedicated Authorization Server (Keycloak or Auth0) supporting Client ID Metadata Documents (CIMD) as primary registration alongside Manual Client Registration and Dynamic Client Registration (RFC 7591) for compatibility across 2025-11-25 and 2026-07-28 MCP clients.

## Alternatives Considered
1. **Static Bearer API keys:** Rejected because consumer web/mobile platforms (Gemini Connected Apps) and modern MCP clients require OAuth 2.1 flows and per-client revocation.
2. **Build a custom OAuth Authorization Server inside Dharana:** Rejected to avoid maintaining custom login, PKCE, and token-issuance cryptography.

## Consequences
- **Positive:** Interoperates cleanly across CLI agents, Gemini Apps Developer Mode, and future consumer MCP hosts with standard token scoping.
- **Negative / Tradeoffs:** Requires running/configuring an external IdP (Keycloak locally/on EC2 or managed Auth0) during Phase 3 rollout.
