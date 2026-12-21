# ADR-0008 — Static documentation and simulated playground

- **Status** Accepted
- **Date** 2026-12-21
- **Deciders** Nitesh Agrawal

## Context
Multiple routes need shared navigation, searchable guides and reproducible
examples on a private S3 origin served through CloudFront.

## Decision
Build website/ with Astro and TypeScript. Generate a Pagefind index from public
guide HTML only. Use explicit .html links for object keys and publish only dist/.
Keep simulations in browser memory, independent of the gateway and real accounts.

## Alternatives Considered
1. Handwritten HTML duplicates navigation and code examples across references.
2. A server-rendered documentation application needs additional hosting and runtime maintenance.

## Consequences
- Shared layouts and static search keep the deployed site self-contained.
- Contributors need Node and npm at build time. Pin development tools via npm's lockfile.
- Verify generated links and simulation fixtures as the backend evolves.
