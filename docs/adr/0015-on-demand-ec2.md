# ADR-0015 — Run the validation stack on demand in Mumbai

- **Status:** Proposed
- **Date:** 2026-12-22
- **Deciders:** Nitesh Agrawal

## Context

The first remote session will validate Dharana. Later sessions will be
occasional, with the service offline in between. The [offline endurance
run](../benchmarks/2026-12-22-offline-endurance.md) observed 1.66 GiB across
seven containers. It excluded host overhead and live model inference.
That measurement supports a pilot, but does not establish production capacity.

## Decision

Use one Linux On-Demand EC2 instance in Mumbai (`ap-south-1`), running
Ubuntu 24.04 LTS and Docker Compose. Start with `t3.large` (2 vCPUs, 8 GiB)
for headroom during startup and indexing. Retain a single 30 GB encrypted
gp3 root volume across stops. Use a temporary public IPv4 address and keep
the canonical MCP URL stable through DNS updates.

Keep the [gateway security boundaries](0010-deployment-observability.md).
Use a dedicated deployment definition and isolated persistent identities.
The [operating plan](../DEPLOYMENT.md#on-demand-mumbai-pilot) and
[budget](../READINESS.md#on-demand-pilot-budget) describe future work.
This proposal authorizes no purchases, issuer changes or model traffic.

## Alternatives considered

1. [Lightsail](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-frequently-asked-questions-faq-billing-and-account-management.html)
   simplifies monthly pricing but continues billing stopped instances.
   Deleting and rebuilding the instance adds recovery work to each session.
2. A 4 GiB EC2 host costs less while running. Its narrower margin for
   Keycloak, the host and the growing graph warrants a separate trial.
3. Keeping an Elastic IP simplifies restarts but incurs idle address charges.

## Consequences

- **Positive:** Compute billing stops between sessions and the same disk
  retains the pilot state.
- **Tradeoffs:** Storage still costs money. A single host has no failover.
  DNS changes and certificate checks add startup time. Mumbai placement
  alone cannot guarantee data residency if external models are enabled.
- **Follow-up:** Validate stop/start persistence, automatic shutdown, backup
  restoration and actual spend before relying on this environment.
