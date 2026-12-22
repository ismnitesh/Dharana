# 3.1.2 Local CLI testing

Base origin/main a857b89. Keep client registration manual and model traffic off.

1. Start with tests/unit/test_local_clients.py for transport, token handling,
   namespace, retry and DLP. Add scripts/check-local.py for a two-session drill.
2. Add deploy/local.yaml, scripts/local.sh and deploy/local_bridge.py to reuse
   the isolated rehearsal gateway and persistent Keycloak service identity.
3. Add deploy/local_worker.py for offline verbatim indexing. Type the worker
   boundary in src/dharana/worker/runner.py. Leave production startup unchanged.
4. Update README.md, docs/README.md, docs/ROADMAP.md, docs/ARCHITECTURE.md
   and docs/adr/0012-local-clients.md. Exercise startup, handoff and restart.
5. Run uv run ruff format --check ., uv run ruff check ., uv run mypy src tests,
   uv run pytest and gitleaks detect --source . --redact --no-git.
