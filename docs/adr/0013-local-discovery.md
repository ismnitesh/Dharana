# ADR-0013 — Local discovery fallback

- **Status** Accepted
- **Date** 2026-12-22
- **Deciders** Nitesh Agrawal

## Context

Antigravity CLI 1.6.2 probes server/discover before initialize. The pinned
gateway rejects this unknown request with HTTP 400. The local adapter exits
without a JSON-RPC response, leaving the client waiting for initialization.

## Decision

The stdio adapter answers this unsupported method with JSON-RPC error
-32601 and the original request ID. Notifications receive no response.
Antigravity then negotiates a supported protocol through initialize. All
supported requests continue through the authenticated HTTP gateway.

## Alternatives Considered

1. Change the public gateway to accept discovery. This would expand the
   protocol contract beyond what the pinned SDK implements.
2. Synthesize a discovery result. This could advertise unsupported features
   and prevent the client from negotiating a compatible protocol.

## Consequences

Current clients can use the same local registration. Revisit this fallback
when upgrading to a gateway that implements discovery. Existing stalled
sessions need a fresh bridge process.
