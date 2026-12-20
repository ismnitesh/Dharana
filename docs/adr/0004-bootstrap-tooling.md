# ADR-0004 — Python project tooling and startup validation

- **Status:** Accepted
- **Date:** 2026-12-20
- **Deciders:** Nitesh Agrawal

## Context

Milestone 1.1 needs reproducible Python 3.12+ environments and validated connection
settings before database drivers or gateway code are introduced.

## Decision

Use uv with a committed lockfile. Use Pydantic v2 DSNs and pydantic-settings
for environment validation. Keep Ruff, strict mypy, pytest and pytest-asyncio
in the development group. Match Ruff and Gitleaks versions to pre-commit.
Run CI on GitHub Actions using checkout, setup-uv and the Gitleaks CLI.
Use Compose for local PostgreSQL, Redis and FalkorDB as specified in the architecture.

## Alternatives Considered

1. Handwritten environment parsing avoids dependencies but duplicates URL validation and error handling.
2. Separate pip requirements for local and CI runs require extra synchronization to keep resolutions equal.

## Consequences

- Developers and CI share a dependency resolution. Invalid service URLs fail at settings construction.
- Version updates require refreshing the lock and checking hook compatibility.
- Test configuration without live services. Exercise real connections when adding each adapter.
