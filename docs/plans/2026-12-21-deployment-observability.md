# Milestone 3.1 — Deployment and observability

Base main 7a49cde. Keep the canonical resource and configured HTTPS issuer.

1. Verify Keycloak registration and audience settings against current docs.
2. Write tests/unit/test_observability.py and tests/unit/test_deployment.py
   first. Cover private metrics, bounded labels, safe logs, packaged assets,
   TLS routing, scope and audience configuration.
3. Record docs/adr/0010-deployment-observability.md and update docs/README.md.
   Add prometheus-client via pyproject.toml and uv.lock. Instrument
   src/dharana/app.py and src/dharana/observability.py.
4. Add Dockerfile, .dockerignore, deploy/nginx.conf, deploy/realm.json,
   deploy/dashboard.json and docs/DEPLOYMENT.md. Include deploy/compose.yaml,
   deploy/rehearse.sh and deploy/smoke.py for isolated verification. Measure
   structured tool outcomes in src/dharana/mcp/server.py. Update docs/ARCHITECTURE.md,
   docs/SECURITY.md, docs/ROADMAP.md and README.md.
5. Run uv run ruff format --check ., uv run ruff check ., uv run mypy src tests,
   uv run pytest, uv run pytest tests/unit tests/integration -q and
   gitleaks detect --source . --redact --no-git. Test disposable containers,
   TLS discovery and signed tool calls. Record any live deployment gaps.
6. Commit in focused changes, push, open PR and request independent review.
