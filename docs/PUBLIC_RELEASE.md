# Public release action tracker

[Release plan](plans/2026-12-28-public-release.md) · [Roadmap](ROADMAP.md) · [Operations checklist](READINESS.md)

**2026-12-28 — Public repository.** A1–A8 are complete. A9 is in progress. Hosted access stays
closed. Roles are proposed owners. Replace the role with a handle when
claimed. Update state to Doing, Blocked or Done in the same PR as the work.
For Blocked, record the dependency and next decision. For Done, append a
dated PR, run or sanitized verification reference in the evidence column.
Keep sensitive findings in a private channel.

## Baseline

At [5daf205](https://github.com/ismnitesh/Dharana/commit/5daf2050c2d6688fbcd54e4966178496a29c6e3a),
[CI](https://github.com/ismnitesh/Dharana/actions/runs/51137602552) passed
both jobs with 107 tests passed and two skipped. The offline benchmark ran.
A local Gitleaks scan of 84 commits found no matches. Repeat these checks
on the release candidate. [Local endurance results](benchmarks/2026-12-22-offline-endurance.md)
do not establish hosted capacity.

## A. Source and static website

| ID | State | Owner | Action and completion criteria | Evidence |
|---|---|---|---|---|
| A1 | Done | Maintainer | Choose a license, review third-party code and asset rights, add LICENSE and align package and website notices. | 2026-12-28 [Apache-2.0](../LICENSE) · [Source and asset review](plans/2026-12-28-a1-license.md) |
| A2 | Done | Security | Review all public-facing refs, history, personal details, deployment examples, PRs, logs and artifacts. Resolve disclosures and rescan all refs with Gitleaks. | 2026-12-28 [Disclosure review and decision](plans/2026-12-28-a2-disclosure.md#attribution-decision) |
| A3 | Done | Web | Resolve all six domutils alerts (#4–#9) and add website checks to CI. | 2026-12-28 · Dependabot marked all six fixed after [PR #21](https://github.com/ismnitesh/Dharana/pull/21). [Website, Python and secrets checks passed on main](https://github.com/ismnitesh/Dharana/actions/runs/52253537931). |
| A4 | Done | Maintainer | Add CONTRIBUTING, code of conduct, issue and PR templates, changelog and root SECURITY.md with a tested private reporting route. | 2026-12-28 · [Contributing](../CONTRIBUTING.md), [conduct](../CODE_OF_CONDUCT.md), [templates](../.github/), [changelog](../CHANGELOG.md) and [private reporting](../SECURITY.md). Maintainer approved the listed inbox and confirmed mail receipt. |
| A5 | Done | Docs | Replace stale Phase 2 status. Lead with offline setup, demo, data flow, limitations and client matrix. Mark only local Codex and agy verified. Align website and roadmap with actual CI coverage. | 2026-12-28 · [Trial and client matrix](../README.md#offline-cli-trial), [A5 plan](plans/2026-12-28-a5-local-first.md) and [site checks](../tests/website/site.test.mjs). Playwright verified the trial links, client guide, FAQ and roadmap locally. |
| A6 | Done | QA | After A3 and A5, follow the [offline trial](../README.md#offline-cli-trial) from a fresh clone without keys. Verify five tools, historical lookup, restart with the printed trial ID and shutdown. | 2026-12-28 · [Clean clone and restart verified](#a6-offline-trial) |
| A7 | Done | Release lead | After A1–A6, record candidate SHA, independent PASS, green python, secrets and website checks, final exposure review, release notes and settings checklist. | 2026-12-28 · [Candidate 711c220, independent PASS, CI, exposure review, draft notes and settings checklist](plans/2026-12-28-a7-release-review.md) |
| A8 | Done | Maintainer | After A7, record explicit publication approval for the SHA and destinations. Change visibility, require PRs and checks, block force pushes and deletion, enable available scanning and verify anonymous clone. | 2026-12-28 · [Publication and safeguards](#a8-public-repository) |
| A9 | Doing | Release lead | After A8, publish the approved tag, notes and static site. Verify signed-out quickstart links, playground and reporting route. Confirm no hosted signup is advertised. | 2026-12-28 · [Alpha published, site update pending](#a9-alpha-release) |

### A6 offline trial

On 2026-12-28 a clean clone of [c965a2e](https://github.com/ismnitesh/Dharana/commit/c965a2eb74bfa9643f4e418c8916eeff5131c1f7)
passed the [README trial](../README.md#offline-cli-trial) with Docker Desktop,
OpenSSL 3.5.10 and `uv sync --locked`. No .env file or model keys were supplied.

A temporary Docker wrapper selected a separate Compose project and image
tag to protect existing volumes. The first probe stalled because the fresh
home hid the Compose plugin from SDK subprocesses. After making the existing
Docker configuration available there, the check passed with unchanged
repository files.

- Two SDK sessions exchanged synthetic records in both directions. The
  [probe](../scripts/check-local.py) checked all five tools, secret masking,
  explicit invalidation and historical lookup.
- After `down` and `up`, `check` with the printed trial ID found both indexed
  episodes and retrieved the earlier fact by its original episode ID.
- Both shutdowns left zero trial containers. The four trial volumes persisted
  until cleanup. The temporary clone, identity, volumes and image tag were
  removed after verification.

This exercise did not test hosted access, live model extraction or real CLI
sessions. The earlier local CLI handoff is recorded in the [roadmap](ROADMAP.md).

### A8 public repository

On 2026-12-28 the maintainer made
[ismnitesh/Dharana](https://github.com/ismnitesh/Dharana) public manually.
A signed-out HTTPS clone matched the independently reviewed
[main commit](https://github.com/ismnitesh/Dharana/commit/436816517a283852657c1cb0be342c8b7f8a1da7).
[CI](https://github.com/ismnitesh/Dharana/actions/runs/52259696544) passed.
The refreshed audit covered 26 branches, 26 PR heads, 103 commits and
98 workflow logs. Gitleaks reported no matches. The README, license,
security policy and contributor guide were accessible without signing in.

GitHub confirmed that main requires PRs, resolved conversations and
up-to-date `python`, `secrets` and `website` checks, including for admins.
Force pushes and deletion are blocked. Fork workflows from outside
contributors require approval. Secret scanning, push protection, private
vulnerability reporting, Dependabot security updates and
[CodeQL](https://github.com/ismnitesh/Dharana/actions/runs/52268502570)
are enabled. On 2026-12-28 GitHub marked both initial findings fixed after
[PR #28](https://github.com/ismnitesh/Dharana/pull/28). The
[main scan](https://github.com/ismnitesh/Dharana/actions/runs/52270784513)
reported zero findings and [all three quality gates](https://github.com/ismnitesh/Dharana/actions/runs/52270785245)
passed at `d0f919a`.

### A9 alpha release

On 2026-12-28 the maintainer approved the prerelease and static site update.
The [v0.1.0-alpha prerelease and notes](https://github.com/ismnitesh/Dharana/releases/tag/v0.1.0-alpha)
are public. The tag points to
[765f049](https://github.com/ismnitesh/Dharana/commit/765f0491bd3ccdf281a9f5d340416852ad3f9dca).
[CI](https://github.com/ismnitesh/Dharana/actions/runs/52271431671) and
[CodeQL](https://github.com/ismnitesh/Dharana/actions/runs/52271430972)
passed. Signed-out checks reached the release, quickstart and private
reporting instructions.

A clean build passed 16 website tests, npm audit and Gitleaks. A local
browser check covered the trial link, search and simulated handoff.
The maintainer will upload the [static build](../website/README.md)
to the existing origin. After deployment verify the
[public site](https://dharana.niteshagrawal.net/), quickstart, playground,
search, license notices, reporting link and 404 page without signing in.
Confirm hosted signup remains closed before marking A9 done.

## B. Invite-only hosted beta

| ID | State | Owner | Action and completion criteria | Evidence |
|---|---|---|---|---|
| B1 | Open | Maintainer | Approve region, infrastructure and model budgets, identity, callbacks, DNS, backup ownership, retention and recovery objectives. | Pending decisions |
| B2 | Waiting | Operations | After B1, complete 3.1.3. Verify persistent storage, two-hour stop, billing alert, restart, queue reconciliation, isolated restore and actual cost. | Pending pilot |
| B3 | Waiting | ML | After B1, run the opt-in provider test and a representative synthetic set. Report errors, cost, Recall@5, temporal accuracy, context size and latency against SPEC targets. | Pending evaluation |
| B4 | Open | Backend | Implement and test tenant quotas, request limits, model spend controls, export and deletion across stores. Document backup expiry, retention and provider disclosures. Verify invalidation and deletion separately. | Pending design |
| B5 | Waiting | Operations | After B2 and B4, complete the [live rollout gate](DEPLOYMENT.md#live-rollout-gate). Test isolation, sustained load, alert delivery, certificate renewal and rollback. | Pending rehearsal |
| B6 | Waiting | QA | After B5, verify remote Codex, agy and Gemini handoff using synthetic data, all five tools, consent prompts and rejected unauthorized calls. | Pending client matrix |
| B7 | Waiting | Maintainer | After B1–B6, record cohort limits, support contact, stop criteria, review date and explicit invitation approval. Review beta results before wider access. | Pending approval |

## After launch

Track feedback through issues. Prioritize reproducible installation failures,
privacy reports through the private route and retrieval regressions. Revisit
a packaged CLI, additional clients, webhook ingestion and workspace sharing
after reviewing demand.
