# Local gateway load test

2026-12-22 · `main` at `e34721a` · Docker Desktop with 10 CPUs and 7.75 GiB · one Uvicorn process on the host

All six timed stages met the [p95 latency targets](../SPEC.md) with zero
errors across 23,997 requests (19,198 searches and 4,799 writes). Throughput
leveled off near 148 requests per second at 8–32 clients during the ramp.
Doubling concurrency from 16 to 32 nearly doubled search p95 latency.
The gateway used about one logical CPU at both levels.

## Workload and latency

Eight synthetic tenants each had eight indexed decisions. A closed loop issued four searches per unique queued write, with no pauses between requests. Searches used a fixed seeded project and writes used a separate inbox. Requests used signed identities and loopback HTTP. Local JWKS and deterministic embeddings replaced external providers. PostgreSQL, Redis and FalkorDB ran in disposable containers. The three-second warm-up is excluded from the timed results.

| Clients | Seconds | Searches | Writes | Errors | Successes/s | Search p95 / p99 ms | Write p95 / p99 ms |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 15.0 | 1087 | 272 | 0 | 90.6 | 13.4 / 16.1 | 9.8 / 11.2 |
| 4 | 20.02 | 2312 | 577 | 0 | 144.3 | 32.4 / 34.7 | 27.0 / 28.5 |
| 8 | 25.03 | 2973 | 744 | 0 | 148.5 | 71.7 / 84.2 | 58.3 / 65.5 |
| 16 | 25.06 | 2983 | 746 | 0 | 148.8 | 144.3 / 160.2 | 129.0 / 142.0 |
| 32 | 25.13 | 2968 | 742 | 0 | 147.6 | 280.4 / 307.8 | 133.3 / 159.6 |
| 8 | 60.04 | 6875 | 1718 | 0 | 143.1 | 76.1 / 106.2 | 60.6 / 103.7 |

Targets are search p95 below 400 ms and write acknowledgement p95 below 250 ms. Response checks include the expected fact in the first five hits, tenant isolation of all returned episode IDs and unique queued write IDs.

## Resource usage

Each cell shows approximate mean CPU as a percentage of one logical CPU and cumulative peak memory in MiB. Gateway memory is process peak RSS. Container memory uses cgroup memory.peak and includes cache. Peaks can occur at different times.

| Clients | Gateway | PostgreSQL | Redis | FalkorDB |
|---:|---:|---:|---:|---:|
| 1 | 60.2% / 177.8 | 5.2% / 85.0 | 0.6% / 24.0 | 16.1% / 136.3 |
| 4 | 94.8% / 177.8 | 9.2% / 91.6 | 0.7% / 24.0 | 25.7% / 136.3 |
| 8 | 97.5% / 177.8 | 16.2% / 96.5 | 0.6% / 24.0 | 25.7% / 136.3 |
| 16 | 98.3% / 177.8 | 22.1% / 107.6 | 0.6% / 24.0 | 25.9% / 136.3 |
| 32 | 98.2% / 177.8 | 21.0% / 114.8 | 0.7% / 24.0 | 25.6% / 136.3 |
| 8 | 96.1% / 177.8 | 16.8% / 122.1 | 0.7% / 24.0 | 25.8% / 136.3 |

## Scope and limits

Including 74 warm-up writes, the gateway returned 4,873 unique write
acknowledgements. The Redis stream contained 4,873 entries. This check
compared counts only.

The worker was stopped. These results exclude queue drain, model costs, external network latency, TLS, identity provider load and sustained growth of the searchable graph. This short local run cannot establish production capacity.
