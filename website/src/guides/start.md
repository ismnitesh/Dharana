---
title: Getting started
group: Getting started
order: 1
---
Dharana lets agents save a project decision and retrieve it in a later session. Start with the [browser playground](/playground.html) for a simulation, or run the real MCP tools on your computer. Hosted signup is closed.

## Offline trial

Install Git, Docker Desktop, OpenSSL 3 or later and uv. Start Docker Desktop and check that `docker compose version` works. No model key, CLI account or .env file is required.

### 1. Get the code

Open a terminal and clone [Dharana on GitHub](https://github.com/ismnitesh/Dharana). If you already have a checkout, open its root directory and skip this block.

```sh
git clone https://github.com/ismnitesh/Dharana.git
cd Dharana
```

### 2. Run all five tools

Run these commands from the repository root. The first run downloads dependencies and Docker images.

```sh
uv sync --locked
sh scripts/local.sh up
sh scripts/local.sh check
```

Look for `PASS` followed by a trial ID. Two test sessions save synthetic decisions, check redaction and retrieve a fact from before it was retired. Save the ID to [check persistence after a restart](https://github.com/ismnitesh/Dharana#offline-cli-trial).

### 3. Try a handoff

With the stack running, [connect Codex and agy](/docs/integrations.html). Both share the same local test account. Use invented data because a CLI can send results to its own provider.

1. Ask Codex to save the decision “Billing uses PostgreSQL for transactions” in project `billing-demo` with `record_memory`.
2. In a new agy session, ask for the latest decision in `billing-demo` using `get_project_timeline`.
3. Ask agy to read the source with `get_episode` and confirm which database billing uses.

### 4. Stop the trial

```sh
sh scripts/local.sh down
```

Shutdown preserves your Docker volumes and local credentials. Keep them private. Run `sh scripts/local.sh up` to start again.

## Beyond the trial

- The offline worker indexes redacted text for keyword search. Use [search_memory](/docs/search_memory.html) for historical lookups and [invalidate_fact](/docs/invalidate_fact.html) to retire outdated facts.
- To use your own identity provider, follow [installation](/docs/install.html). The [provider-backed worker](/docs/security.html) can send redacted content off the machine.
- Already have a development server and access token? [Record your first memory](/docs/first.html).
