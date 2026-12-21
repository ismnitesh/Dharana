# Milestone 1.3 — OAuth resource server and gateway

Start from origin/main on feat/1.3-mcp-gateway. Context7 queries for
/modelcontextprotocol/python-sdk and /modelcontextprotocol/modelcontextprotocol
covered stateless Streamable HTTP, transport security and OAuth resource discovery.
Check the installed FastMCP signature before implementation.

1. Document choices in docs/adr/0006-mcp-gateway.md and docs/README.md.
   Add approved packages in pyproject.toml and uv.lock.
2. Start tests/unit/test_gateway.py with signed fixture tokens, rotation, invalid
   claims, discovery, host/origin, scopes, malformed requests and tool schemas.
   Add config.py settings, auth/{__init__,metadata,verifier}.py, app.py and
   mcp/{__init__,server}.py under src/dharana.
3. Start tests/integration/test_gateway.py with real tenant-scoped writes, reads,
   token limits, timeline filters, queue delivery and retries. Update db/repositories.py,
   add queue/{__init__,streams}.py and wire CI in .github/workflows/ci.yml.
4. Update README.md, .env.example, docs/ARCHITECTURE.md, docs/SECURITY.md and
   docs/ROADMAP.md. Run uv sync --all-extras, uv run ruff format --check .,
   uv run ruff check ., uv run mypy src tests, uv run pytest, pre-commit run
   --all-files, gitleaks detect --source . --redact --no-git and MCP Inspector
   against local fixtures. Measure write latency. Push, open PR and get review.
