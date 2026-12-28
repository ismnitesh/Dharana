# Dharana public release plan

Proposed 2026-12-28 against `origin/main` at `5daf205`. Follow the
[action tracker](../PUBLIC_RELEASE.md) for owners, dependencies and evidence.
The [roadmap](../ROADMAP.md) remains the record of feature delivery.

**Publish the source and static documentation first.** A developer should
be able to clone Dharana, run the five tools locally with synthetic data
and see how a decision changes over time without buying model access.
Keep hosted accounts closed during this release. The proposed version names
and effort estimates below are planning aids. Publication requires a separate
maintainer decision at each stage.

## 1. Prepare a local-first alpha

Allow roughly 3–5 focused days, excluding review and license decisions.

1. Start the disclosure review and license decision immediately. In parallel,
   fix the website dependency alerts and put its tests in CI. Use focused PRs
   so fixes can land while the maintainer reviews publication scope.
2. Update the README and website together. Show a dated decision, a correction
   and a historical lookup. Distinguish the simulated playground, offline
   stack and provider-backed operation. Describe what leaves the machine,
   including the possibility that a CLI forwards results to its own provider.
3. Rehearse the documented install from a clean checkout. Test persistence,
   shutdown and troubleshooting. Have a second reader follow the instructions
   without a maintainer's existing configuration.
4. Freeze a candidate commit. Record its SHA, test results, disclosure review
   and remaining limitations in the tracker or a linked release PR. Repeat
   affected checks for any changed candidate. Keep private findings out of
   public evidence, including commit history.

## 2. Publish and verify the alpha

Once A1–A7 pass, the maintainer decides whether to publish that exact
revision as `v0.1.0-alpha`. Confirm the repository, included refs, website
destination and release notes before changing visibility. Enable available
repository safeguards immediately, then verify anonymous access from a
signed-out session. Publish the tag, release notes and static site only
after those checks. Keep the MCP endpoint private.

If a check fails, pause promotion and record an owner for the fix. For an
exposure, restrict access, revoke exposed credentials, assess affected data
and follow the private reporting process. Assume public copies may persist.
For a broken install, withdraw the affected release and publish a corrected
version after a fresh rehearsal.

## 3. Validate hosting separately

After infrastructure and model spend are approved, follow
[3.1.3](../DEPLOYMENT.md#on-demand-mumbai-pilot) with synthetic records.
Complete the [recovery and release checks](../READINESS.md), evaluate
provider quality against [product targets](../SPEC.md) and verify remote
client handoff under milestone 3.2. Allow roughly 1–2 weeks for the pilot
and client work. Scope data controls and operational work separately.

Invite a limited cohort only after B1–B6 pass. Agree on cohort size,
spend ceiling, observation period and stop conditions before inviting users.
Pause intake for suspected tenant leakage, failed recovery or breached
spending limits. Revoke access where needed and rehearse rollback before
resuming. General availability requires a separate review of incidents,
quality, costs and support capacity after the beta.

Shared workspaces, GitHub ingestion and a packaged CLI can follow the alpha.
