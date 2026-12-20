# Milestone 1.1 — Project bootstrap

Base branch is `docs/task-branch-workflow`. Work on `chore/1.1-project-bootstrap`.

1. Record dependency choices in `docs/adr/0004-bootstrap-tooling.md` and link from `docs/README.md`. Configure `pyproject.toml` and generate `uv.lock`.
2. Start with failing `tests/unit/test_config.py` cases for missing, invalid and valid service URLs and credential disclosure. Implement `src/dharana/__init__.py` and `src/dharana/config.py`.
3. Add local-only `docker-compose.yml` and `.env.example`. Document startup in `README.md` and settings in `docs/ARCHITECTURE.md`.
4. Add `.github/workflows/ci.yml` and mark verified items in `docs/ROADMAP.md`.

Run `uv sync`, `uv run ruff format --check .`, `uv run ruff check .`, `uv run mypy src tests`, `uv run pytest tests/unit`, `uv run pytest`, `docker-compose --env-file .env.example config -q` and `gitleaks detect --source . --redact --no-git`. Push the task branch after verification.
