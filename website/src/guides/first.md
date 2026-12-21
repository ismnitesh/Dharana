---
title: Your first memory
group: Getting started
order: 4
---
This walkthrough uses a running local gateway. To practice with fictional responses instead, open the [tool simulator](/playground.html?tool=record_memory).

## Connect

Start the MCP Inspector from the project directory.

```sh
npx @modelcontextprotocol/inspector
```

Select Streamable HTTP and enter `http://127.0.0.1:8000/mcp`. Supply your development bearer token in the authorization header. Use the [expected audience](/docs/auth.html) and both read and write scopes. Connect and list the tools. Expect `record_memory`, `get_project_timeline`, `get_episode`, `search_memory` and `invalidate_fact`.

## Write a decision

Select `record_memory` and supply these arguments.

```json
{
  "project": "checkout-api",
  "title": "Store orders in PostgreSQL",
  "content": "Orders and payments must commit together. Use a single transaction.",
  "memory_type": "decision",
  "source_agent": "inspector",
  "idempotency_key": "checkout-storage-v1"
}
```

Save the returned `episode_id`. Expect `queued` on first submission. Sending identical arguments again should give `duplicate` and the original identifier.

## Verify the source

Select `get_project_timeline` and send the following filter.

```json
{"project":"checkout-api","memory_types":["decision"],"limit":5}
```

Look for the ID you saved. Pass it as the only field, `episode_id`, to `get_episode`. Compare title, redacted content and status. You can read the entry before the worker processes it.

## Search after indexing

Once the worker marks the episode indexed, try [search_memory](/docs/search_memory.html).

```json
{"query":"Where do orders live?","project":"checkout-api","limit":5}
```

Use the returned `episode_id` to check a source. If a fact needs correcting, pass its `fact_id` and a reason to [invalidate_fact](/docs/invalidate_fact.html). A historical search before the cutoff can still return the fact.

## Continue in another session

Reconnect as the same user, with read access. Repeat the timeline query without pasting the original decision. If it is missing, check the project slug and date window before troubleshooting extraction.
