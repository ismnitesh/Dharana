# 2.1 — Temporal graph extraction and async worker

Base e3b4dde on main. Context7 /getzep/graphiti confirmed add_episode with
entity_types, reference_time, group_id, uuid and custom_extraction_instructions.
Check driver and group constraints against the locked version.

1. Record dependency, isolation and recovery decisions in docs/adr/0007-graph-worker.md
   and docs/README.md. Update pyproject.toml and uv.lock.
2. Write failing tests/unit/test_graph.py for ontology, namespace binding, escaping,
   redaction and retry identity. Implement src/dharana/graph/{__init__,ontology,engine}.py.
3. Write tests/integration/test_worker.py and tests/integration/test_graph.py for
   actual stream delivery, tenant boundaries, retry, reclaim, dead letters and
   contradiction history with deterministic model responses.
4. Implement src/dharana/worker/{__init__,runner}.py, config.py and owner-scoped
   operations in db/repositories.py as needed. Update .github/workflows/ci.yml,
   README.md, docs/ARCHITECTURE.md, docs/SECURITY.md and docs/ROADMAP.md.
5. Run uv sync --all-extras, uv run ruff format --check ., uv run ruff check .,
   uv run mypy src tests, uv run pytest with PostgreSQL, Redis and FalkorDB,
   gitleaks detect --source . --redact --no-git and pre-commit run --all-files.
   Push the task branch, open the PR and get independent review.
