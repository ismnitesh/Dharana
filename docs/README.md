# Dharana Documentation

All product specifications, architecture designs, security invariants, decision records, and task plans live in this directory and are treated as living engineering artifacts.

## Document Index

| Path | Purpose | Update Cadence |
|---|---|---|
| [`SPEC.md`](./SPEC.md) | Product vision, user journeys, MCP tool contracts, NFRs, and eval targets | When product scope or tool schemas change |
| [`ARCHITECTURE.md`](./ARCHITECTURE.md) | Component topology, Python module boundaries, Postgres/Graph schemas, and data flows | When modules, schemas, or infra change |
| [`ROADMAP.md`](./ROADMAP.md) | Phased milestones (Phase 1–4) with concrete tasks and exit criteria | Mark tasks complete and refine upcoming milestones |
| [`SECURITY.md`](./SECURITY.md) | Threat model, OAuth 2.1 requirements, tenant isolation, DLP rules, and test matrix | Whenever auth, scopes, or security controls change |
| [`adr/`](./adr/) | Immutable Architecture Decision Records (MADR format) | Add a new numbered ADR for every major technical decision |
| [`plans/`](./plans/) | Ephemeral per-milestone implementation plans generated before coding | Create per feature/milestone; keep committed for traceability |

## Architecture Decision Records

- [ADR-0000: ADR Template](./adr/0000-template.md)
- [ADR-0001: Wrap `graphiti-core` Behind a Custom Authenticated MCP Gateway](./adr/0001-wrap-graphiti-core-behind-oauth-gateway.md)
- [ADR-0002: Async Write-Side Extraction with Synchronous Durability and DLP Redaction](./adr/0002-async-ingestion-and-dlp-pipeline.md)
- [ADR-0003: OAuth 2.1 Resource Server with CIMD Primary and DCR/Manual Fallback](./adr/0003-oauth21-resource-server-and-client-registration.md)
- [ADR-0004 — Python project tooling and startup validation](./adr/0004-bootstrap-tooling.md)
- [ADR-0005 — Tenant-scoped PostgreSQL writes and secret masking](./adr/0005-postgres-dlp.md)
- [ADR-0006 — Authenticated stateless MCP gateway and Redis delivery](adr/0006-mcp-gateway.md)
- [ADR-0007 — Graphiti ingestion, namespace encoding and worker recovery](adr/0007-graph-worker.md)
- [ADR-0008 — Static documentation and simulated playground](adr/0008-static-docs.md)
- [ADR-0009 — Scoped hybrid retrieval and audited fact invalidation](adr/0009-hybrid-retrieval.md)
- [ADR-0010 — Deployment and telemetry boundaries](adr/0010-deployment-observability.md)

- [ADR-0011 — Website dependency and readiness tests](adr/0011-readiness.md)

- [ADR-0012 — Local clients with a shared test identity](adr/0012-local-clients.md)

- [ADR-0013 — Local discovery fallback](adr/0013-local-discovery.md)

- [ADR-0014 — Repository safeguards](adr/0014-repository-guards.md)
- [ADR-0015 — On-demand EC2 pilot in Mumbai](adr/0015-on-demand-ec2.md)
- [ADR-0016 — Website domutils override and CI](adr/0016-website-domutils.md)
- [ADR-0017 — Local realm import](adr/0017-local-realm-import.md)

## Operations

[Public release plan](plans/2026-12-28-public-release.md) · [Action tracker](PUBLIC_RELEASE.md)

[Run the isolated TLS rehearsal and configure monitoring](DEPLOYMENT.md).

[Production readiness checks, costs and rollout gates](READINESS.md).
