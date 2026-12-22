# ADR-0014: Repository safeguards for private development

- **Status:** Proposed
- **Date:** 2026-12-22
- **Deciders:** Nitesh Agrawal

## Context

GitHub denied branch protection and rulesets for the current private plan.
Hosted code scanning and secret scanning are disabled. A checkout scan misses
secrets added and removed within a branch.

## Decision

Copy the reviewed scripts/pre-push into the local hooks directory. Reject
updates to main and scan each remaining non-deletion tip with Gitleaks.
In CI, retain the checkout scan, scan history including merge diffs and
run Ruff security rules on src. Exclude S101 because the application uses
assertions for internal invariants.

## Alternatives Considered

1. Hosted enforcement requires changes to account entitlements.
2. CI alone discovers leaks only after a push and cannot prevent direct pushes.

## Consequences

- **Positive:** Uses existing tools and keeps the repository private.
- **Negative / Tradeoffs:** Local hooks can be skipped. Full scans grow with
  history. Ruff checks patterns and has narrower coverage than CodeQL.
- **Follow-up Actions:** Revisit required PRs and mandatory python and secrets
  checks when branch protection becomes available.
