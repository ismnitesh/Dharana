# A2 — Pre-publication disclosure review

Stacked on PR #18 at `c7d8fa1` for the current release tracker.

1. Inventory remote branches, tags and pull refs. Scan reachable history
   including merge diffs, commit metadata and the working tree.
2. Inspect tracked examples and deployment files. Review GitHub conversations,
   workflow logs, artifacts and release assets in private temporary storage.
3. Update docs/PUBLIC_RELEASE.md with sanitized evidence and any remaining
   decision. Recheck the publication candidate before changing visibility.
4. Run formatting, lint, mypy, pytest, Gitleaks and independent PR review.

No history rewrites, deletion of remote data or publication.

## Evidence collected on 2026-12-28

| Surface | Scope and result |
|---|---|
| Git | Full clone, 18 remote heads, no tags, 18 PR heads and 2 merge refs. Gitleaks scanned 88 commits including merge diffs with no matches. |
| Source and history | Checked filenames, email and path patterns, endpoints, environment examples, deployment files and scanner exceptions. Found synthetic fixtures and runtime credential references. No production credentials identified. |
| GitHub | Inspected 18 PRs, 26 conversation comments and 72 workflow run logs. Gitleaks found no matches in downloaded material. No standalone issues, inline comments, formal reviews, commit comments, releases or Actions artifacts were returned. Wiki and Discussions were disabled. |
| Publication decision | Historical attribution required review. See the decision below. |

A clean scanner result cannot establish that all information is suitable
for public disclosure. Details of the attribution finding stay private.

## Attribution decision

On 2026-12-28 the maintainer confirmed that the historical contact address
is already public. Retain existing attribution and Git history. This closes
A2. A7 still requires a final disclosure review and A8 requires explicit
approval before publication.

At `08d80ba`, the refresh covered 19 branch heads, 19 PR heads and no tags.
Gitleaks found no matches in 90 locally reachable commits (including two
previously fetched merge refs), the four additional workflow logs or the
updated PR discussions. GitHub returned no releases or Actions artifacts.

## Repeat for the candidate

1. Record the exact intended SHA. Compare remote branches, tags and PR refs
   with a fresh full clone. Include PR heads and available merge refs.
2. Run `gitleaks git . --redact --log-opts="--all -m"` and
   `gitleaks detect --source . --redact --no-git`. Inspect author and
   committer metadata separately. Check any new files and scanner exceptions.
3. Review new discussions, workflow runs, release assets and artifacts since
   this snapshot. Follow pagination and record unavailable material as a gap.
4. Record a sanitized decision in A2. A7 requires a final review of the
   actual candidate, including any changes after this snapshot.
