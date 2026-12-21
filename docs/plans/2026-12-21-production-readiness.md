# 3.1.1 — Production readiness

Base main 45e71d4. Independent of website copy PR #9. Retain all branches.
No paid requests or live changes.

1. Add a failing dependency regression in tests/website/dependencies.test.mjs.
   Patch website/package.json and package-lock.json and verify npm ci, audit,
   npm test and the Astro build. Record docs/adr/0011-readiness.md.
2. In tests/integration/test_readiness.py run concurrent signed requests
   with identical project names and idempotency keys. Check isolation and
   query visibility. Add explicit opt-in tests/evals/test_provider.py for
   synthetic extraction and embedding plus a default-off guard test.
3. Test disposable backup and restoration in scripts/recover-local.sh.
   Confirm restored owner-scoped data, graph and queue records.
4. Document costs, evidence and remaining gates in docs/READINESS.md,
   docs/ROADMAP.md and docs/README.md.
5. Verify Ruff format/check, mypy src tests, pytest with disposable services,
   Gitleaks, website audit/build/tests and pre-commit. Push and review.
