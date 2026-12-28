---
title: Getting started
group: Getting started
order: 1
---
Dharana gives engineering agents a shared record of what changed and why. Each agent connects to the same authenticated Model Context Protocol (MCP) gateway. The project slug groups entries within one account.

## Choose a path

- **Explore without setup.** Open the [playground](/playground.html) and play a handoff between two fictional agents. Inspect the JSON trace for each step.
- **Try all five tools locally.** Run the offline trial below with synthetic data. No model key or CLI account is needed.
- **Run the gateway with your own identity provider.** Follow [installation](/docs/install.html) with a local checkout and a configured identity provider.
- **Use an existing development server.** Start with [your first memory](/docs/first.html) if you already have an access token.

## Offline trial

Use Docker Desktop, OpenSSL 3 and uv in a trusted repository checkout. Run from the repository root. Initial setup downloads dependencies and images.

```sh
uv sync --locked
sh scripts/local.sh up
sh scripts/local.sh check
sh scripts/local.sh down
```

Look for `PASS` and a trial ID. Two SDK sessions save synthetic decisions, verify redaction, invalidate facts and retrieve their history. Shutdown retains local Docker volumes and credentials. Keep both private.

The local worker indexes redacted text for keyword search without model calls. Correct facts explicitly with [invalidate_fact](/docs/invalidate_fact.html). The [provider-backed worker](/docs/security.html) can send redacted content off the machine. A connected CLI may also send results to its own provider.

See [client compatibility](/docs/integrations.html) before connecting an agent.

## How a handoff works

1. Save one short, self-contained engineering decision. Include the consequence and reason.
2. In a fresh session, list recent entries for the same project. Read the titles and dates before selecting a source.
3. Fetch the chosen entry by ID. Check whether a newer decision supersedes it before changing code.

> All five tools run locally. [Search indexed facts](/docs/search_memory.html) or [retire a fact](/docs/invalidate_fact.html) while keeping its history. Public deployment is pending.

## What to keep

A useful memory might say “Use PostgreSQL for checkout because orders and payments must commit together. See migration 42.” Keep the code itself in version control. Do not paste logs, credentials or customer records.
