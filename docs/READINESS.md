# Production readiness — 3.1.1

Local evidence only. No live deployment or paid model traffic is authorized
by running the default suite. Keep [deployment](DEPLOYMENT.md) and client
onboarding as separate steps.

## Build dependencies

From `website/`, run `npm ci`, `npm audit` and `npm test` with Node 26
to match the website CI job. The lockfile pins css-what 8.1.0 for both
SVGO and css-select. Track the [selector](https://github.com/advisories/GHSA-4x64-245j-54h4),
[second](https://github.com/advisories/GHSA-2xp8-p559-r942) and
[third](https://github.com/advisories/GHSA-9j36-46c5-8qff) advisories.
Check the default branch alerts again after merge. The override is temporary.
See [ADR-0011](adr/0011-readiness.md).

The css-select 6 override pins domutils 4.1.0. Verify `npm ls domutils`
and confirm closure of Dependabot alerts #4–#9 on the default branch
after merge. See [ADR-0016](adr/0016-website-domutils.md).

## Rehearse recovery

From the root, run `bash scripts/recover-local.sh --suite` with Docker,
OpenSSL, Bash and uv. The script creates its own loopback ports, temporary
directory and disposable containers. It uses synthetic records, disables
provider opt-in and cleans up its own resources. Omit `--suite` for just
the incident rehearsal.

Eight subjects share a slug and idempotency key. The test issues 24 concurrent
write attempts and 32 concurrent reads covering own and foreign episode IDs,
timelines and search. Expect eight distinct receipts and no foreign results.
This is a bounded correctness exercise, not a sustained throughput estimate.

With writers stopped, the drill takes a PostgreSQL custom-format dump and
Redis and FalkorDB RDB snapshots. It stops the original containers, restores
to new containers from the same images and checks migration parity. It
compares owner IDs, episode IDs, statuses, content hashes, stream entries,
graph facts and provenance. Query timing, cache status and graph version
are volatile metadata. A signed gateway probe then verifies all eight restored
accounts can read their own data, cannot read a neighbor's episode, and
can search the restored graph.

### Live recovery checklist

- [ ] Agree on acceptable data loss and downtime. Record backup retention,
  backup owner, restore operator, region and incident contacts.
- [ ] Stop ingress, drain and pause workers, and capture one coordinated
  recovery point. Record schema, image digests, stream offsets and time.
  Include the IdP database and configuration separately.
- [ ] Encrypt and verify off-host backups. Restrict restore access. Test key
  recovery separately and keep credentials out of logs and archives.
- [ ] Restore into a private replacement stack with matching versions.
  Check owner-scoped reads, audit cutoffs, queue receipts, graph provenance
  and failed jobs before resuming workers. Reconcile queued but unpublished
  episodes. Never replay successful writes indiscriminately.
- [ ] Measure restore time and missing writes against agreed objectives.
  Resume traffic gradually and retain the prior stack for rollback.

## Optional model quality smoke test

Only after separate cost approval, supply `OPENAI_API_KEY` privately and set
`DHARANA_TEST_FALKORDB_URL` to an empty disposable graph on 127.0.0.1.
Run only this test with opt-in scoped to the command.

```sh
DHARANA_RUN_PROVIDER=synthetic-only uv run pytest -q tests/evals/test_provider.py
```

Graphiti extracts a fictional billing decision and embeds a paraphrased
question. The expected PostgreSQL fact must appear in the top five vector
results with the correct namespace and source ID. This can involve multiple
billable requests. Discard the graph after the test. One example cannot
establish real-world recall. Keep the offline benchmark for repeatability.

## On-demand pilot budget

The [Mumbai pilot](adr/0015-on-demand-ec2.md) targets **US$5 per month**
for occasional testing. Plan a US$10 monthly [AWS budget alert](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html). Billing
notifications can arrive late and cannot cap spend. The planned
[two-hour stop](DEPLOYMENT.md#on-demand-mumbai-pilot) limits unattended runtime.

Estimates checked 2026-12-22 use [Mumbai Linux On-Demand and gp3 rates](https://aws-pricing.com/ap-south-1.html)
and [AWS public IPv4 pricing](https://aws.amazon.com/vpc/pricing/).
Confirm rates in the target account before provisioning.

- Retain one 30 GB gp3 volume at $0.0912 per GB-month with baseline I/O.
- Add $0.0896 per running hour for t3.large and $0.005 for one temporary IPv4.
- Estimate in USD = `30 × 0.0912 + running hours × (0.0896 + 0.005)`.
  Round only the final result. Hours include startup and shutdown.

| Running hours in a month | Estimated monthly subtotal |
| ---: | ---: |
| 0 | $2.74 |
| 5 | $3.21 |
| 10 | $3.68 |
| 20 | $4.63 |
| 50 | $7.47 |

[Stopping EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Stop_Start.html)
ends compute charges while [EBS storage](https://aws.amazon.com/ebs/pricing/)
continues billing. Release the temporary address on stop. Exclude taxes,
DNS, backups, transfer, monitoring, secrets management, model usage and
[surplus CPU credits](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-performance-instances-unlimited-mode.html)
from these subtotals. Price those separately before approving the pilot.

## Release checklist

- [ ] Confirm no outstanding dependency alerts and review container images.
- [ ] Set a model budget, run the opt-in evaluation and inspect extraction quality.
- [ ] Review sustained load, provider limits and recovery objectives.
- [ ] Approve the host, region, costs, issuer, callbacks and production secrets.
- [ ] Verify private data ports, certificate renewal, alert delivery, dashboard
  queries, logging filters and rollback before opening public traffic.
- [ ] Complete the [live rollout gate](DEPLOYMENT.md#live-rollout-gate) before
  onboarding real clients.
