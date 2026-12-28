# A7 release candidate review

**2026-12-28 · Private · Publication pending maintainer approval**

The reviewed source and static site candidate is
[`711c220e39ba29087447667156ae245ac33841a4`](https://github.com/ismnitesh/Dharana/commit/711c220e39ba29087447667156ae245ac33841a4).
This report follows the candidate. Merging it advances main. Before A8,
review the new commits, refresh the exposure inventory and verify CI on
the actual default branch tip. Record the exact tip and proposed tag target
in the approval request. If the candidate changes, repeat the affected checks
and independent review. No visibility, tag, deployment or DNS changes were made.

## Evidence

| Check | Result |
|---|---|
| Independent candidate review | PASS against parent `c965a2eb74bfa9643f4e418c8916eeff5131c1f7`. Only the tracker changed after the [A6 trial](../PUBLIC_RELEASE.md#a6-offline-trial). The candidate tree matches [reviewed PR #25](https://github.com/ismnitesh/Dharana/pull/25#issuecomment-8144485756). |
| [Main CI](https://github.com/ismnitesh/Dharana/actions/runs/52258405974) | `python`, `secrets` and `website` passed. Python reported 107 passes and two skips, including a pass for the offline benchmark. Website tests passed 15/15. The Python and secrets jobs warn about the Node runtime for checkout v4. |
| Source | A fresh mirror matched all 25 branch heads and 25 pull request heads. No tags or temporary merge refs were advertised. Gitleaks scanned 101 commits including merge diffs and separately checked the worktree. No matches. |
| Disclosure | Reviewed attribution, paths, example files, scanner exceptions and changes since [A2](2026-12-28-a2-disclosure.md). The maintainer approved the existing attribution and reporting contact. No additional disclosure blocker identified. |
| GitHub | Reviewed 25 PRs and 33 conversation comments. No standalone issues, inline comments, formal reviews, commit comments, releases, deployments or Actions artifacts returned. Gitleaks found no matches in the downloaded discussions and all 95 workflow run logs. No open Dependabot alerts. |
| Static files | Local npm audit reported zero vulnerabilities. The build and all 15 tests passed. Gitleaks found no matches in the generated site. |

The [offline trial](../../README.md#offline-cli-trial) used an existing Docker
installation. A second reader reviewed the instructions without running them
on a separately configured machine. Check `docker compose version` in the
client environment before setup. Live model quality, remote client handoffs
and hosted capacity remain outside this alpha.

## Proposed release notes for v0.1.0-alpha

Dharana gives AI agents a shared record of project decisions within one
account. Try all five MCP tools locally with synthetic data, retire a fact
and retrieve its earlier state. The offline trial needs Docker Desktop,
OpenSSL 3 and uv. No model key is required.

- Start with the [offline trial](https://github.com/ismnitesh/Dharana/blob/711c220e39ba29087447667156ae245ac33841a4/README.md#offline-cli-trial).
  Local Codex and agy sessions have exchanged decisions in both directions.
- The browser playground simulates a handoff. Hosted signup is closed.
  Remote clients, Claude Code and Gemini remain unverified.
- Offline search uses keywords. Correct facts explicitly. Shutdown preserves
  data and credentials. Redaction can miss sensitive information. Connected
  CLIs and an optional provider-backed worker may send data off the machine.
- Original code and site assets use Apache-2.0. Keep third-party notices.
  Report suspected vulnerabilities [privately](https://github.com/ismnitesh/Dharana/blob/711c220e39ba29087447667156ae245ac33841a4/SECURITY.md).

## Publication checklist

### A8 · Repository owner

- [ ] Refresh [the disclosure checks](2026-12-28-a2-disclosure.md#repeat-for-the-candidate)
  including this report, new PR discussions and logs. Pause for any unresolved
  finding. Scans cannot rule out every disclosure.
- [ ] Obtain explicit approval for `ismnitesh/Dharana`, the exact main SHA,
  all exposed refs and history, tag target, release notes and site destination.
  Visibility applies to the whole repository. Use a separate release repository
  if only a subset is approved.
- [ ] Confirm emergency access and prepare protections before the switch.
  Main was unprotected at review. Wiki, Discussions and Pages were disabled.
  Actions had read-only default workflow permissions and could not approve PRs.
  Check fork workflow approval, write permissions and secrets before accepting
  external contributions.
- [ ] After authorization, make the repository public. Require PRs and
  `python`, `secrets` and `website` on main, block force pushes and deletion,
  verify protections and enable available secret scanning, push protection
  and dependency alerts. Check out the expected SHA with a signed-out clone.
- [ ] Stop promotion if safeguards fail. For an exposure, restrict access,
  revoke affected credentials and follow [private reporting](../../SECURITY.md).
  Assume public copies may persist.

### A9 · Release lead

- [ ] Verify the approved tag points to the approved SHA. Publish the notes
  and build from that checkout with locked packages. Deploy only the contents
  of `website/dist/` with license notices.
- [ ] Confirm the proposed sitemap origin `https://dharana.niteshagrawal.net`
  and [static routing](../../website/README.md) before deployment. Keep MCP
  and discovery traffic private. Do not change the OAuth contract.
- [ ] From a signed-out session check quickstart links, reporting contact,
  playground, search, assets, 404 handling and absence of hosted signup.
  Record URLs in the [tracker](../PUBLIC_RELEASE.md). On failure pause
  promotion, restore the previous site if available and rehearse the fix.
