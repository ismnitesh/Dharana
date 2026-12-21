---
title: Troubleshooting
group: Operations
order: 15
---
Distinguish HTTP connection failures from tool results. The gateway sets `isError` on tool errors and supplies a code, message and recovery hint.

## Inspect a tool error

```json
{
  "error_code":"INVALID_ARGUMENT",
  "message":"Invalid tool input.",
  "recovery_hint":"Check the schema in tools/list."
}
```

- `INVALID_ARGUMENT` — check required fields, unknown keys, UUID format and date bounds. Dates need a timezone.
- `NOT_FOUND` — verify the episode ID in your own timeline. For an unknown tool, refresh tools/list and check its release status.
- `FORBIDDEN` — request the scope indicated on the tool page.
- `UNAVAILABLE` — check the backing services and retry with unchanged arguments and idempotency key. A write may already have committed.

## Empty timeline

The default window covers the last 14 days. Supply an earlier `since`, confirm the slug and clear type filters. A different account can have an independent project with the same name.

## Stuck ingestion

If readiness fails, check PostgreSQL and Redis first. If reads succeed but entries stay queued, check the worker process and its Redis URL. If an entry is failed, follow the [worker guide](/docs/operations.html).

## Client cannot connect

Verify the client can reach the gateway host and the endpoint ends with `/mcp`. A browser returning the website HTML means the request reached the static origin. For permission failures see [authentication](/docs/auth.html).
