---
name: verify-mcp-conformance
description: Verify Dharana's MCP Streamable HTTP endpoint, OAuth 2.1 metadata (RFC 9728/8707), ToolAnnotations, tenant isolation, and payload token caps after changing auth/, mcp/, or retrieval/ code. Skip for documentation-only edits.
---

# Verify MCP & Security Conformance

## Checklist to Execute
1. **Static checks:** Run `uv run ruff check .` and `uv run mypy src tests`.
2. **Auth & Metadata verification:**
   - Confirm `GET /.well-known/oauth-protected-resource` returns valid RFC 9728 JSON containing the canonical `resource`, `authorization_servers`, and `scopes_supported`.
   - Confirm `POST /mcp` without Bearer token returns `401` with `WWW-Authenticate` pointing to `resource_metadata`.
   - Confirm tokens with wrong `aud`, expired `exp`, or missing `dharana:write` scope are rejected (`401`/`403`).
3. **Tool Surface & Annotations Audit:**
   - Verify exactly the 5 budgeted tools are exposed: `search_memory`, `get_episode`, `get_project_timeline`, `record_memory`, `invalidate_fact`.
   - Confirm read tools declare `readOnlyHint=True, destructiveHint=False`.
   - Confirm mutating tools (`record_memory`, `invalidate_fact`) declare `readOnlyHint=False, destructiveHint=True`.
4. **Error & Token Budget Verification:**
   - Confirm malformed inputs return structured MCP tool errors (`isError=True`) with `recovery_hint`, never raw Python tracebacks.
   - Confirm `search_memory` truncates cleanly below 2,500 estimated tokens and `get_episode` below 4,000 estimated tokens.
5. **Run Test Suite:** Execute `uv run pytest tests/unit tests/integration -q` and report exact pass/fail counts.
