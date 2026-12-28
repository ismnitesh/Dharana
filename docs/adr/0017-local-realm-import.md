# ADR-0017 — Resolve the local client credential during realm import

- **Status** Proposed
- **Date** 2026-12-28
- **Deciders** Dharana maintainers

## Context

The disposable TLS rehearsal and the persistent CLI trial both import a
service client into Keycloak. The CLI needs the same identity after restart.
The generated realm is a configuration template shared with the container.

## Decision

Write the literal `${SMOKE_SECRET}` placeholder in the generated realm.
Use Keycloak's [realm import substitution](https://www.keycloak.org/server/importExport#_using_environment_variables_within_the_realm_configuration_files).
Only Keycloak receives this value in its container environment. Compose
requires a nonempty value. Both launchers generate hexadecimal credentials.

Regenerate the local import on each successful startup using a temporary
file and rename. Preserve the private client file and identity volume.
Keep the existing signed requests, issuer, audience and scopes.

## Alternatives considered

1. Restrict the generated file's permissions. This retains a second copy
   and can prevent the container user from reading the import.
2. Rotate the client on every launch. Keycloak skips existing realms at
   startup, so the bridge would lose access to the persisted account.

## Consequences

The import can be regenerated without reading the client credential.
The private trial directory and Keycloak database still hold credentials.
Docker administrators can inspect container environment values. Use these
scripts only on a trusted machine with synthetic data. Keep Docker inspection
output and rendered Compose configuration private. This approach is limited
to local testing.

Verify the TLS rehearsal, a clean trial, replacement of an older generated
import and historical retrieval after restart.
