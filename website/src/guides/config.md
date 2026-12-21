---
title: Configuration
group: Getting started
order: 3
---
Supply settings through the process environment or a private `.env` file loaded with uv. The site build needs none of these values.

## Storage endpoints

- `DHARANA_POSTGRES_URL` identifies the PostgreSQL database used by migrations, gateway and worker. Check the host and database name before applying schema changes.
- `DHARANA_REDIS_URL` points to the Redis instance for ingestion. Both processes must use the same stream database.
- `DHARANA_FALKORDB_URL` uses a Redis-compatible URL for a dedicated graph instance. Keep this separate from the queue.

## Gateway only

`DHARANA_ISSUER` is the exact HTTPS issuer. `DHARANA_JWKS_URL` is the HTTPS endpoint for its public signing keys. Both must be absolute URLs without embedded credentials, query strings or fragments.

The protected resource is fixed at `https://dharana.niteshagrawal.net/mcp`. The loopback transport address is a separate setting in your client. See [authentication](/docs/auth.html).

Search combines keyword ranking and graph traversal by default. Set `DHARANA_SEARCH_API_KEY` privately to add vector retrieval. This sends redacted queries to OpenAI and may incur charges.

## Worker only

`DHARANA_SEMAPHORE_LIMIT` controls concurrent project ingestions. The default is 4 and the valid range is 1–32. Allow a database connection per active job per process.

Provide `OPENAI_API_KEY` securely to the worker environment only when intentionally using the default model clients. The public site, gateway and offline tests do not need this key.
