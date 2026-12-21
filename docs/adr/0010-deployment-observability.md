# ADR-0010 — Isolate the gateway edge, identity rehearsal and telemetry

- **Status** Accepted
- **Date** 2026-12-21
- **Deciders** Nitesh Agrawal

## Context

We need to test TLS discovery and protected MCP calls locally without touching
public DNS, issuing permanent credentials or sending memories to a model.
Request paths, headers, tool arguments and unknown method names can contain
secrets. Tool performance includes errors returned with HTTP 200.

## Decision

Run a single non-root gateway process per container behind an Nginx route
allowlist. Keep the resource URI fixed. Rehearse on an internal Compose
network with a disposable HTTPS Keycloak realm. Use manual registration
with PKCE and restrict experimental CIMD to allowlisted origins. Keep
registration administration outside the gateway.

Use prometheus-client with one registry per gateway, a loopback-only scrape
route and tool timers inside MCP dispatch. Count successful new episode
redactions at commit. Emit JSON events with bounded labels to stdout.
Disable proxy header trust and raw access logs in the container.

## Alternatives considered

1. Publishing metrics through the public proxy exposes operational data
   and makes access depend on a second public authorization policy.
2. Inferring tool errors from proxy logs misses structured MCP failures
   and risks storing parameters and credentials.
3. A mocked issuer alone cannot verify realm import and resource binding.

## Consequences

The dashboard uses a Prometheus collector in the gateway network namespace.
Counters reset on restart. Each replica needs its own scrape target.
Keycloak feature behavior can change, so pin and retest the image.
The isolated stack does not establish public reachability, live client
compatibility, or production identity provider readiness.
