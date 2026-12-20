# 1.2 PostgreSQL persistence and DLP

Branch feat/1.2-postgres-dlp from origin/main. Context7 lookup for
/sqlalchemy/sqlalchemy confirmed PostgreSQL ON CONFLICT with RETURNING.

1. Record choices in docs/adr/0005-postgres-dlp.md and docs/README.md.
   Add approved drivers and migration tools in pyproject.toml and uv.lock.
2. Test secret families, counts, malformed input and safe text in
   tests/unit/test_redactor.py before adding src/dharana/dlp/{__init__,redactor}.py.
3. Write tests/integration/test_persistence.py for migrations, pre-SQL masking,
   tenant isolation, metadata and racing duplicates. Then add
   src/dharana/db/{__init__,models,repositories}.py, alembic.ini,
   migrations/env.py, migrations/script.py.mako and migrations/versions/0001_initial.py.
4. Run PostgreSQL 16 tests in .github/workflows/ci.yml. Update README.md,
   docs/ARCHITECTURE.md and docs/ROADMAP.md.
5. Run uv run ruff format --check ., uv run ruff check ., uv run mypy src tests,
   uv run pytest against disposable Postgres, Alembic upgrade/check/downgrade,
   pre-commit run --all-files and gitleaks detect --source . --redact --no-git.
   Push, open PR and obtain independent review.
