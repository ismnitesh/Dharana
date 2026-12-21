# Production readiness — 3.1.1

Local evidence only. No live deployment or paid model traffic is authorized
by running the default suite. Keep [deployment](DEPLOYMENT.md) and client
onboarding as separate steps.

## Build dependencies

From `website/`, run `npm ci`, `npm audit` and `npm test` with Node 22.18+
or a compatible current release. The lockfile pins css-what 8.1.0 for both
SVGO and css-select. Track the [selector](https://github.com/advisories/GHSA-4x64-245j-54h4),
[second](https://github.com/advisories/GHSA-2xp8-p559-r942) and
[third](https://github.com/advisories/GHSA-9j36-46c5-8qff) advisories.
Check the default branch alerts again after merge. The override is temporary.
See [ADR-0011](adr/0011-readiness.md).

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

## Illustrative monthly budget

Use US dollars and a single Linux Lightsail instance with public IPv4 as a
planning example. No hosting provider has been selected. Assume 40 GB-month
of billable snapshots at $0.05 per GB-month, or $2 total.

| Scenario | Compute | Snapshots | Monthly subtotal |
| --- | ---: | ---: | ---: |
| 4 GB development host | $24 | $2 | $26 |
| 8 GB pilot host | $44 | $2 | $46 |

Sources checked 2026-12-21 include [Lightsail pricing](https://aws.amazon.com/lightsail/pricing/)
and [snapshot billing](https://docs.aws.amazon.com/lightsail/latest/userguide/amazon-lightsail-faq-snapshots.html).
These single-host options have no failover. Measure memory and storage
under representative traffic before selecting a plan. Add region-specific
transfer overages, independent backups, domain fees, monitoring, taxes and
any managed databases or IdP. Budget model usage separately by multiplying
monthly extraction input, extraction output and embedding token volumes by
their respective provider rates. Measure retries and query embeddings too.

## Release checklist

- [ ] Confirm no outstanding dependency alerts and review container images.
- [ ] Set a model budget, run the opt-in evaluation and inspect extraction quality.
- [ ] Review sustained load, provider limits and recovery objectives.
- [ ] Approve the host, region, costs, issuer, callbacks and production secrets.
- [ ] Verify private data ports, certificate renewal, alert delivery, dashboard
  queries, logging filters and rollback before opening public traffic.
- [ ] Complete the [live rollout gate](DEPLOYMENT.md#live-rollout-gate) before
  onboarding real clients.
