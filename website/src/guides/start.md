---
title: Getting started
group: Getting started
order: 1
---
Dharana gives engineering agents a shared record of what changed and why. Each agent connects to the same authenticated Model Context Protocol (MCP) gateway. The project slug groups entries within one account.

## Choose a path

- **Explore without setup.** Open the [playground](/playground.html) and play a handoff between two fictional agents. Inspect the JSON trace for each step.
- **Run the gateway.** Follow [installation](/docs/install.html) with a local checkout and a configured identity provider.
- **Use an existing development server.** Start with [your first memory](/docs/first.html) if you already have an access token.

## How a handoff works

1. Save one short, self-contained engineering decision. Include the consequence and reason.
2. In a fresh session, list recent entries for the same project. Read the titles and dates before selecting a source.
3. Fetch the chosen entry by ID. Check whether a newer decision supersedes it before changing code.

> All five tools run locally. [Search indexed facts](/docs/search_memory.html) or [retire a fact](/docs/invalidate_fact.html) while keeping its history. Public deployment is pending.

## What to keep

A useful memory might say “Use PostgreSQL for checkout because orders and payments must commit together. See migration 42.” Keep the code itself in version control. Do not paste logs, credentials or customer records.
