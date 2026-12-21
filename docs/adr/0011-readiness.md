# ADR-0011 — Website selector dependency and readiness tests

- **Status** Accepted
- **Date** 2026-12-21
- **Deciders** Nitesh Agrawal

## Context

The static build resolves css-what 7 through SVGO and css-select. Three
Dependabot alerts identify 8.1.0 as patched. A normal dependency update
leaves both paths on 7. Provider calls incur costs and a restore rehearsal
needs exclusive control over storage.

## Decision

Pin css-what 8.1.0 via an npm override in the website. Test both the lockfile
and actual SVG selector optimization. Keep the gateway dependency set unchanged.
Use isolated temporary stores for recovery. Require explicit opt-in for a
separate synthetic provider evaluation and disable that option in the drill.

## Alternatives considered

1. Waiting for a compatible SVGO release leaves known alerts in the build.
2. Forcing an automatic audit fix can replace unrelated build dependencies.
3. Exercising an existing stack could overwrite data or contact an external
   model with private memories.

## Consequences

The override crosses a major version boundary. Keep Node compatible with
the patched package and remove the override once both upstream ranges admit
a patched version. The compatibility test exercises one common stylesheet.
Recovery exercises a paused disposable stack. Live capacity, backup operations
and paid model behavior require separate verification.
