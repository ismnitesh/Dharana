---
name: implement-milestone
description: Plan and execute a Dharana roadmap milestone from docs/ROADMAP.md using TDD, clean architecture boundaries, ADR documentation, and full local verification. Use when starting any milestone or feature task in this repository.
---

# Implement Dharana Milestone

## Workflow

Before editing, follow the task branch rules in AGENTS.md. Create a new branch per task and make small, focused commits. After the verification gate, push to the matching branch on origin and verify its tip.

1. **Ground in Specs:** Read `docs/ROADMAP.md` for the target milestone, plus relevant sections of `docs/SPEC.md`, `docs/ARCHITECTURE.md`, and `docs/SECURITY.md`.
2. **Verify Current SDK Docs:** If the task touches `mcp` (FastMCP), `graphiti-core`, `sqlalchemy`, or OAuth 2.1 metadata, query Context7 first to verify current APIs and signatures.
3. **Write a Task Plan:** Create `docs/plans/YYYY-MM-DD-<milestone-slug>.md` listing exact files to create/modify, test cases to write first, and verification commands.
4. **Strict TDD Implementation:**
   - Write failing unit/integration tests first.
   - Implement minimal, strongly typed code (`mypy --strict` clean) respecting module boundaries in `docs/ARCHITECTURE.md`.
   - Verify tests turn green and refactor for clarity.
5. **Update Living Docs:**
   - Check off completed items in `docs/ROADMAP.md`.
   - Update `docs/ARCHITECTURE.md` or `docs/SPEC.md` if any contract changed.
   - Run the `write-adr` skill if any non-trivial architectural tradeoff was made.
6. **Final Verification Gate (Required before completion):**
   - `uv run ruff format --check . && uv run ruff check .`
   - `uv run mypy src tests`
   - `uv run pytest`
   - `gitleaks detect --source . --redact --no-git`

7. **Before merging into main:** Follow the independent review procedure in AGENTS.md. Spawn the `reviewer` agent on the current main and PR head commits. Resolve blockers, rerun checks and obtain fresh review after changes. Report the verdict and wait for explicit merge approval.
