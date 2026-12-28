# Deployment and monitoring

## Rehearse locally

From the repository root, with Docker Compose v2 or newer, OpenSSL 3+ and
uv installed, run `sh deploy/rehearse.sh`. Allow Docker Desktop to mount
your temporary directory. The build pulls public images and locked Python
dependencies. Runtime services share an internal network without host ports.
The script creates disposable keys, a one-day certificate and a service
account in a temporary copy of the realm. It removes its own Compose project,
volumes and temporary files on exit. Build cache and images can remain.

Keycloak resolves the local client credential at import time. Keep rendered
Compose configuration and Docker inspection output private. For an existing
offline CLI trial, run `sh scripts/local.sh up` after upgrading to refresh
the generated realm file. Keep the private client file and volumes together.
See [ADR-0017](adr/0017-local-realm-import.md).

Nginx serves the canonical domain via a Docker DNS alias. The gateway trusts
the temporary certificate only inside the container. The check applies
migrations, validates Nginx, exercises discovery, tests the metrics boundary
and challenges, and writes and reads a synthetic episode over HTTPS. It does
not run extraction, make external model calls or modify public DNS.

## Identity configuration

Read the [Keycloak MCP guide](https://www.keycloak.org/securing-apps/mcp-authz-server)
alongside [the realm template](../deploy/realm.json). Local Keycloak 26.8.4
enables experimental `cimd,resource-indicators`. The resource client attribute
`resource_url` remains `https://dharana.niteshagrawal.net/mcp`. Send that exact
`resource` on authorization and token requests. Request only the necessary
`dharana:read` and/or `dharana:write` scopes. Never add the admin scope.

- The manual public client `dharana-local` requires authorization code and
  S256 PKCE. Its sole callback is `http://127.0.0.1:8765/callback`.
  The audience mapper targets the resource client. Use a dedicated registered
  client with the actual callback for each host during onboarding.
- The example CIMD policy restricts HTTPS metadata and same-domain redirects
  to `claude.ai`. Loopback callback clients should use manual registration.
  The isolated network cannot retrieve a public metadata document. Validate
  the exact trusted client and redirect requirements before rollout.
- Manual registration is the fallback. For clients requiring DCR, use an
  administrator-issued short-lived initial access token and a restricted
  registration policy. Do not enable unrestricted anonymous registration.
  Inspect scopes, callback URLs, audience mapper and PKCE before authorizing.
- The smoke client is generated only for the test and uses client credentials.
  Its success does not verify interactive consent, external CIMD fetches,
  dynamic registration or actual CLI and Gemini sessions.

## Monitor the gateway

Run one process per replica. Scrape from the same network namespace using a
Prometheus sidecar with a target of `127.0.0.1:8000` and path `/metrics`.
Do not publish that listener. Import [dashboard.json](../deploy/dashboard.json)
into Grafana and choose a Prometheus datasource. It shows tool p95, tool
outcomes, HTTP responses and redactions on new episodes. Rates require at
least two scrapes. HTTP 200 can carry a structured MCP error.

Collect gateway stdout as JSON lines. Select events with `event=http` or
`event=tool` and drop unrelated process output before Loki ingestion.
Group by route, status, tool and outcome. Keep duration as a numeric field.
Request bodies, headers, query strings, subjects and identifiers must stay
out of labels and logs.

## Live rollout gate

The local Compose file uses disposable storage and Keycloak development mode.
Keep it off production hosts. Before a separately approved live deployment:

1. Provision persistent stores, a backed-up production IdP and a trusted TLS
   certificate. Review the issuer and JWKS URL. Apply least-privilege
   network rules and keep private endpoints inaccessible at the edge.
2. Build the root Dockerfile. Supply gateway settings via a secret manager.
   Run `alembic upgrade head` once from the image after backing up PostgreSQL.
   Run the default gateway command and a separate
   `python -m dharana.worker.runner` process with worker credentials.
3. Load [nginx.conf](../deploy/nginx.conf) in the Nginx HTTP context on a
   dedicated listener with upstream DNS name `gateway`. Mount the certificate
   chain and key under `/etc/nginx/tls`. Check `nginx -t` before switching traffic.
4. Verify public discovery, TLS, readiness, rejection of invalid tokens,
   scoped tool calls, ingestion and monitoring. Keep the previous image
   available for rollback. This milestone adds no database migration.
5. Begin client onboarding only after a successful live verification.

## On-demand Mumbai pilot

[ADR-0015](adr/0015-on-demand-ec2.md) proposes a single-host validation
environment. The following `scripts/cloud.sh` operations are design targets.
The script and cloud deployment do not yet exist.

### Before the first session

- Obtain approval for provisioning and the [budget](READINESS.md#on-demand-pilot-budget).
  Confirm the AWS account, region, instance identity, DNS ownership and
  notification recipient. Limit automation to the pilot resources and records.
- Use a dedicated Compose definition. Keep the local shared identity, test
  realm, development Keycloak mode and disposable credentials off this host.
  Use production-mode Keycloak with its own persistent database and role.
  Review the public issuer, JWKS endpoint and PKCE callbacks before exposure.
- Publish only Nginx on TCP 443. Keep administration, data stores, metrics
  and the gateway listener private. Plan Let's Encrypt DNS validation with
  narrowly scoped credentials. Check expiry and renew before serving traffic
  even after a long stop. Keep secrets outside the repository and logs.
- Use synthetic records. Keep paid calls disabled. The production worker
  requires provider credentials. A model-free remote trial needs an explicitly
  isolated synthetic indexer before testing ingestion. Keep OpenAI extraction
  and query embeddings behind separate cost and data-use approval.

### Planned session controls

| Operation | Expected behavior |
| --- | --- |
| `start` | Verify the target, start the stopped instance and arm a two-hour automatic stop independent of the client terminal. Check storage, service health and certificate validity. Publish the current address and verify DNS, TLS, OAuth discovery and signed calls before declaring readiness. |
| `status` | Report instance state, shutdown deadline, DNS agreement, certificate expiry, service health, queue lag, pending jobs and dead letters without credentials or memory content. |
| `backup` | Follow the [recovery checklist](READINESS.md#live-recovery-checklist). Capture a coordinated encrypted copy off the host, including identity state. Verify the copy and record the restore point. |
| `stop` | Close ingress, withdraw pilot DNS records that reference the temporary address and allow cached records to expire. Drain work, flush persistent stores, shut down cleanly and confirm EC2 is stopped. Retain the volume. |

Use the same stop procedure on timeout. Allow for DNS TTL and draining
before the deadline. If draining stalls, preserve queued and pending work
for reconciliation and report the incomplete drain. Alert on failures,
including stale DNS, and verify the actual EC2 state independently.
Never substitute termination or volume deletion for a failed stop.

### Validation

Exercise manual and automatic stops separately. Capture synthetic episode
IDs before shutdown. On restart verify the current address, client identity,
authenticated retrieval, graph provenance and queue recovery without
duplicate indexing. Reject unauthenticated calls. Restore an encrypted
backup into an isolated environment and measure missing writes and recovery
time. Review actual charges before extending the pilot. The
[live rollout gate](#live-rollout-gate) still applies.
