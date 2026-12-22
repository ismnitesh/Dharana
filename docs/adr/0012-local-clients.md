# ADR-0012 — Local clients with a shared test identity

- **Status** Accepted
- **Date** 2026-12-22
- **Deciders** Nitesh Agrawal

## Context

Two CLI sessions need repeatable handoffs on a Mac without provider calls,
public DNS, global trust changes or credentials in client settings.

## Decision

Run the existing rehearsal stack under a separate Compose project with named
volumes, including the Keycloak development database. Each CLI starts a stdio
adapter via Docker exec. It obtains a scoped token for each request using one
local service account and forwards JSON to the stateless HTTP gateway on
container loopback. The configured issuer, audience and verifier stay intact.

Use a dedicated test indexer behind the Redis worker. Save a single redacted
fact for each episode with deterministic identifiers, provenance and validity
time. Keep the adapter and indexer outside the production image.

## Alternatives Considered

1. Publish ports and configure interactive OAuth in both clients. This needs
   local certificate trust and separate callback registrations.
2. Run extraction through a hosted model. That introduces external data
   transfers and unpredictable costs during a transport test.

## Consequences

Both sessions can read and change the same synthetic data. Anyone who can
use Docker or access the private state can act as this identity. Only use a
trusted checkout and machine. This exercise covers keyword retrieval and
explicit invalidation. Interactive login, model quality, automatic conflicts
and production capacity require separate tests.
