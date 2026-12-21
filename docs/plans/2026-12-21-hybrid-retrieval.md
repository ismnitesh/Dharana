# Milestone 2.2 — Hybrid retrieval, temporal queries and invalidation

Base 12340f3 on main. No website branch dependencies. Context7 checked
Graphiti search methods, FastMCP CallToolResult and async SQLAlchemy. Verify
signatures against the installed Graphiti 1.0.1 FalkorDB driver.

1. Test five tools, annotations, scopes, strict schemas, RRF, time boundaries
   and byte budgets in tests/unit/{test_gateway,test_retrieval}.py.
2. Exercise real graph and SQL provenance, isolation, redacted audit and
   invalidation retries in tests/integration/test_retrieval.py. Add fixtures
   in tests/conftest.py and tests/evals/{__init__,test_benchmark}.py.
3. Record decisions in docs/adr/0009-hybrid-retrieval.md and docs/README.md.
   Update src/dharana/db/{models,repositories}.py and
   migrations/versions/0002_fact_invalidation.py. Implement
   src/dharana/retrieval/{__init__,service}.py and graph/search.py.
4. Wire app.py, config.py and mcp/server.py. Update README.md and
   docs/{SPEC,ARCHITECTURE,SECURITY,ROADMAP}.md.
5. Verify migration round trip and parity, uv run ruff format --check .,
   uv run ruff check ., uv run mypy src tests, uv run pytest, uv run pytest
   tests/unit tests/integration -q, pre-commit run --all-files, gitleaks
   detect --source . --redact --no-git and the 50+ episode benchmark.
   Push, open PR, obtain independent review and wait for merge approval.
