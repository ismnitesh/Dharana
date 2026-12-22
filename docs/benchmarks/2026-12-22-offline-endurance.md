# Dharana offline endurance test

December 22, 2026 · main `fed2d72` · isolated Docker Desktop stack

All 2,400 requests succeeded over five minutes. The offline worker indexed
600 decisions and caught up while writes continued. Search p95 was 19.8 ms
and write acknowledgement p95 was 21.3 ms. Both met the [latency targets](../SPEC.md).

Unlike the [gateway load test](2026-12-22-local-load.md), this run measured
retrieval from a growing graph at a fixed request rate.

## Workload

One synthetic client used Keycloak and Nginx TLS to issue eight scheduled MCP calls per second. One in four calls wrote a short, distinct decision to the same project. Other requests read episodes until the worker caught up, then searched for an earlier decision by its unique term. Searches checked for the originating episode in the first five results. The client excluded the two newest writes from search selection.

## Queue recovery and graph growth

At 30 seconds the test launched the offline worker with a backlog of 60.
At 33.64 seconds the first zero-lag, zero-pending observation coincided
with 68 graph edges. The 3.64 seconds include startup and polling delay.
Queue depth counts undelivered and pending entries. Redis retained
acknowledged entries in the stream.

| Elapsed s | Writes to date | Graph edges | Lag + pending | Write p95 ms | Search p95 ms |
|---:|---:|---:|---:|---:|---:|
| 29.9 | 60 | 0 | 60 | 18.4 | – |
| 59.89 | 120 | 120 | 0 | 18.0 | 20.0 |
| 89.89 | 180 | 180 | 0 | 18.4 | 17.4 |
| 119.89 | 240 | 240 | 0 | 22.6 | 22.6 |
| 149.89 | 300 | 300 | 0 | 25.9 | 21.6 |
| 179.89 | 360 | 360 | 0 | 15.3 | 14.0 |
| 209.89 | 420 | 420 | 0 | 14.5 | 14.0 |
| 239.89 | 480 | 480 | 0 | 14.6 | 14.3 |
| 269.89 | 540 | 540 | 0 | 14.6 | 14.5 |
| 299.89 | 600 | 600 | 0 | 13.5 | 14.9 |

## End-to-end response times

| Operation | Successful | p50 ms | p95 ms | p99 ms |
|---|---:|---:|---:|---:|
| write | 600 | 12.4 | 21.3 | 24.6 |
| read | 202 | 8.9 | 13.3 | 14.7 |
| search | 1598 | 11.9 | 19.8 | 23.0 |

All 600 unique receipt IDs matched the Redis entries, indexed PostgreSQL
rows and graph targets. No jobs went to the dead-letter queue. All 1,598
searches returned the expected episode in the first five hits.

## Resources

Docker stats supplied 18 snapshots with all seven services running. Values exclude the load generator. CPU is a percentage of one logical CPU. Sampling can miss brief peaks.

| Service | First MiB | Last MiB | Highest observed MiB | Highest sampled CPU |
|---|---:|---:|---:|---:|
| gateway | 159.7 | 159.6 | 160.2 | 9.8% |
| graph | 265.1 | 282.1 | 282.1 | 3.4% |
| keycloak | 965.4 | 991.6 | 992.3 | 1.0% |
| nginx | 20.0 | 19.9 | 20.7 | 1.0% |
| postgres | 84.9 | 90.1 | 90.6 | 3.3% |
| redis | 33.7 | 34.1 | 34.5 | 1.4% |
| worker | 84.7 | 118.6 | 119.4 | 118.3% |

Highest simultaneous sample was 1.66 GiB, excluding host and Docker overhead.

The offline worker stores one verbatim fact per episode. The test excludes live model extraction and embeddings, public networking and multi-client bursts. A five-minute run cannot establish sustained production capacity or rule out slow memory growth.
