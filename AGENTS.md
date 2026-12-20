# AGENTS.md — Dharana

Dharana is a centralized, bi-temporal memory and context service for AI agents, exposed as a remote Model Context Protocol (MCP) server over Streamable HTTP with OAuth 2.1.

## Source of Truth (Read Before Coding)
- Product requirements & tool contracts: `docs/SPEC.md`
- System topology, package layout & schemas: `docs/ARCHITECTURE.md`
- Phased milestones & acceptance criteria: `docs/ROADMAP.md`
- Auth, tenant isolation & DLP invariants: `docs/SECURITY.md`
- Architecture Decision Records: `docs/adr/`
- Active task plans: `docs/plans/`

## Tech Stack & Tooling
- **Language / Runtime:** Python 3.12+, managed exclusively with `uv`
- **MCP Gateway:** Official MCP Python SDK (`mcp` / `FastMCP`), ASGI (`uvicorn`)
- **Validation & Settings:** Pydantic v2 (`pydantic`, `pydantic-settings`)
- **Primary Store:** PostgreSQL 16+ (`sqlalchemy[asyncio]`, `asyncpg`, `alembic`)
- **Queue:** Redis Streams (`redis.asyncio`) or PostgreSQL `SKIP LOCKED`
- **Bi-Temporal Graph:** `graphiti-core` backed by FalkorDB (default local) or Neo4j 5.26+
- **Quality Gates:** `ruff`, `mypy --strict`, `pytest`, `pytest-asyncio`, `gitleaks`

## Core Commands
Use exact commands below (create `pyproject.toml` in Milestone 1.1 if not yet present):
- Install / sync deps: `uv sync --all-extras`
- Format & lint: `uv run ruff format --check . && uv run ruff check .`
- Type check: `uv run mypy src tests`
- Unit tests: `uv run pytest tests/unit -q`
- Full test suite: `uv run pytest`
- Secret scan: `gitleaks detect --source . --redact --no-git`
- Local stack: `docker compose up -d`
- MCP Inspector check: `npx @modelcontextprotocol/inspector`

## Repository Layout
```text
src/dharana/
  config.py            # Typed pydantic-settings config (never hardcode secrets)
  app.py               # ASGI app wiring FastMCP + healthz/readyz + RFC 9728 metadata
  auth/                # OAuth 2.1 TokenVerifier, JWKS cache, RFC 8707 aud + scope guards
  mcp/                 # Tool registrations (5-tool budget), schemas, structured errors
  dlp/                 # Deterministic secret redaction (regex + entropy) before storage/LLM
  db/                  # SQLAlchemy models, repositories, Alembic migrations
  worker/              # Async ingestion consumer, graphiti-core wrapper, DLQ handling
  retrieval/           # Hybrid search orchestration, temporal filtering, token budget caps
tests/
  unit/                # Pure unit tests (no external network or DB required)
  integration/         # Postgres / Redis / FalkorDB / OAuth verification tests
  evals/               # Recall@5, temporal accuracy, and token efficiency harness
docs/                  # Specs, architecture, roadmap, security, ADRs, and task plans
.agents/skills/        # Repo-local Agent Skills (auto-discovered by Codex and agy)
```

## Engineering & Agent Workflow Rules
1. **Plan before non-trivial changes:** Check `docs/ROADMAP.md` and write a short implementation plan in `docs/plans/YYYY-MM-DD-<slug>.md` before modifying multiple modules.
2. **Test-Driven Development (TDD):** Write failing tests before implementing behavior. Every bug fix must include a regression test.
3. **Keep diffs focused:** Implement one milestone task at a time. Avoid speculative abstractions or unrelated refactors.
4. **Verify before reporting done:** Run `uv run ruff check .`, `uv run mypy src tests`, and `uv run pytest` (and `gitleaks` if touching configs/fixtures). Fix all failures before concluding.
5. **Document architecture decisions:** Any new dependency, schema change, protocol tradeoff, or security boundary change requires a new ADR in `docs/adr/` (use the `write-adr` skill) and an update to `docs/ARCHITECTURE.md` or `docs/SPEC.md` if contracts change.
6. **Use live docs for fast-moving SDKs:** Before writing code against `mcp` (FastMCP), `graphiti-core`, or OAuth 2.1 metadata specs, verify current APIs via Context7 rather than relying on stale training patterns.

## Hard Security Invariants (Never Violate)
- **Zero-trust tenancy:** Derive `owner_id` exclusively from the verified JWT `sub` claim—never accept `owner_id` or raw `group_id` from tool inputs.
- **No reference Graphiti MCP server:** Embed `graphiti-core` strictly behind Dharana's authenticated gateway and DLP pipeline.
- **DLP before persistence & LLM:** Redact secrets before writing episodes to PostgreSQL or sending content to extraction models.
- **No secrets in repo:** Never commit `.env`, API keys, JWTs, or private keys. Test fixtures must use clearly fake placeholder values marked safe for `gitleaks`.
- **Actionable MCP errors:** Return structured MCP tool errors (`isError=True`) with recovery guidance; never leak raw tracebacks to clients.

## Task branches and commits

- Before starting each implementation task, create a fresh branch named for the task, such as `chore/1.1-project-bootstrap`. Start from updated main unless the task depends on an unmerged branch. Identify that base explicitly. Never implement directly on main.
- Keep commits small and focused on a single change. Stage only related files and leave unrelated work untouched.
- After verification, push the task commits to the same branch on origin with `git push -u origin HEAD`. Confirm the remote tip matches local HEAD. Report the branch and any checks that could not run. Do not merge automatically.

## Independent review before every merge into main

All changes to main go through a pull request, including documentation and hotfixes.

1. After pushing, verify the current remote main and PR head commits. Spawn a separate `reviewer` agent from `.codex/agents/reviewer.toml` with those exact SHAs, the task, PR context and check results. Review the entire diff against main, including any stacked work. The implementer cannot substitute a self-review.
2. Record the verdict, commit pair, findings and check results in the handoff. If review is unavailable or incomplete, leave the PR pending. Fix blocking issues in focused commits on the task branch, rerun checks and request fresh review.
3. Require PASS, green required checks and explicit user authorization before merging. Recheck both remote SHAs immediately before merge. If either changed, repeat review and checks on the new comparison. Respect any additional GitHub protections. Never bypass review by pushing directly to main.

## Approval Boundaries
- **Run freely:** File edits inside repo, `uv run ruff`, `uv run mypy`, `uv run pytest`, `gitleaks`, local read-only inspections, creating task branches, focused local commits and ordinary pushes to the corresponding task branch on origin.
- **Ask before executing:** Adding new third-party dependencies, pushing to main or any other destination, force pushes or destructive Git operations, modifying Docker host/production deployment configs, or changing OAuth issuer/audience contracts.
