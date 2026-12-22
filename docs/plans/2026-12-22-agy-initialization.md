# Antigravity local initialization

Base origin/main eabe578. Reproduced agy 1.6.2 sending server/discover
before initialize. The pinned gateway rejects this probe with HTTP 400.

1. Reproduce the discovery and fallback sequence in tests/unit/test_local_clients.py.
2. In deploy/local_bridge.py return JSON-RPC method not found for the
   unsupported probe. Keep supported methods on the authenticated HTTP path.
3. Document reconnect steps in README.md and the transport choice in
   docs/adr/0013-local-discovery.md, docs/README.md and docs/ARCHITECTURE.md.
4. Check isolated agy startup and sh scripts/local.sh check. Run uv run ruff
   format --check ., uv run ruff check ., uv run mypy src tests, uv run pytest
   and gitleaks detect --source . --redact --no-git.
