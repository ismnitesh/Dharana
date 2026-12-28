# ADR-0016 — Website domutils override and CI

- **Status** Proposed
- **Date** 2026-12-28
- **Deciders** Dharana maintainers

## Context

Astro 7.5.2 uses SVGO 4.1.0, which selects css-select 6. Its domutils
range (^3.2.2) excludes 4.1.0, the patched version for Dependabot alerts
#4–#9. The website build is separate from the Python test suite.

## Decision

Override domutils to 4.1.0 only under css-select 6 in website/package.json.
Retain the [css-what override](0011-readiness.md). Run a clean install,
audit, type check, static build and Node tests in a dedicated Node 26
job on every push and pull request.

## Alternatives considered

1. A lockfile refresh within the existing range leaves domutils on 3.x.
2. Forcing css-select 7 changes SVGO's direct selector engine and several
   more dependency ranges. The narrower override keeps that engine stable.

## Consequences

The lockfile test checks every installed path recorded for domutils. The
SVGO test exercises stylesheet optimization across the major version change.
It covers one selector example. Audit results also depend on registry access
and advisories published after a commit.

Remove the override once upstream ranges resolve a patched version on their
own. Check npm ls, repeat the CI steps and verify default-branch alerts.
