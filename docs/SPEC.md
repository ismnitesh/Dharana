# Product Specification: Dharana — Centralized Multi-Agent Memory & Context Service

**Document Status:** v1.0 (Active Baseline)  
**Target Endpoint:** `https://dharana.niteshagrawal.net/mcp`  
**Primary Protocols:** Model Context Protocol (MCP 2026-07-28 / 2025-11-25 compatibility), Streamable HTTP, OAuth 2.1

---

## 1. Executive Overview

### Problem Statement
Software engineers increasingly split work across terminal coding agents (`agy`, `codex`, Claude Code), IDE copilots, and consumer web/mobile AI surfaces (Gemini Web and Mobile App). Session context stays trapped inside each tool's local runtime or proprietary chat history. Pasting raw transcripts or loading entire repositories degrades reasoning, inflates token spend, and surfaces outdated decisions alongside current truth.

### Product Vision
**Dharana** is a centralized, protocol-native **Context & Memory Service** exposed as a remote **MCP Server** over Streamable HTTP. Instead of scraping local CLI log files or syncing static cloud-drive text blobs, every connected agent authenticates via OAuth 2.1 and reads/writes structured, bi-temporal knowledge on demand through a compact progressive-disclosure tool contract.

### Core Design Goals
- **Protocol-native interoperability:** One remote HTTPS `/mcp` endpoint serves CLI coding agents, autonomous workers, and Gemini Web/Mobile apps identically.
- **Progressive disclosure over context stuffing:** Search tools return compact ranked facts with provenance IDs; agents fetch full episode details only when a hit is directly relevant.
- **Temporal state resolution:** Contradictory updates invalidate superseded facts with timestamps rather than creating duplicate conflicting entries.
- **Strict security boundaries:** OAuth 2.1 audience binding, server-enforced namespace isolation, write-side secret redaction, and prompt-injection framing are built into the gateway from day one.

### Explicit Non-Goals
- **No local log scraping:** Dharana will not parse private CLI directories or rely on fragile filesystem watchers.
- **No cloud-drive file syncing:** Dharana will not mirror memory into Google Docs or flat Markdown folders as a transport workaround.
- **No replacement chat UI:** Dharana is headless memory infrastructure (paired with telemetry dashboards), not an end-user chat client.

---

## 2. Target Clients & Core User Journeys

### Supported Client Matrix

| Client Surface | Transport | Auth Method | Primary Role | Integration Surface |
|---|---|---|---|---|
| **Antigravity CLI (`agy`)** | Streamable HTTP (`POST /mcp`) | OAuth 2.1 (PKCE + CIMD/DCR) or scoped PAT | Read & Write | Native MCP config + project instruction rules |
| **OpenAI Codex CLI (`codex`)** | Streamable HTTP (`POST /mcp`) | OAuth 2.1 (PKCE + CIMD/DCR) | Read & Write | `codex mcp add dharana --url ...` + `codex mcp login dharana` |
| **Claude Code & Other MCP CLIs** | Streamable HTTP (`POST /mcp`) | OAuth 2.1 (PKCE + CIMD/DCR) | Read & Write | Native remote MCP registration |
| **Gemini Web & Mobile App** | Streamable HTTP (`POST /mcp`) | OAuth 2.1 (DCR or Manual Client ID/Secret) | Read & Write (with confirmation cards) | Gemini Apps Developer Mode (`gemini.google.com/devmode`) / Connected Apps Platform |
| **CI/CD & Autonomous Workers** | Authenticated Webhook / API | OAuth 2.1 Client Credentials | Write-only | PR merge, deploy, and incident note ingestion |

### Core User Journeys
1. **Terminal-to-Web Continuity:** During a coding session in `agy` or `codex`, the agent fixes a production bug and calls `record_memory` with root cause, changed files, and rollback command. Hours later on Gemini Mobile, the user asks about the fix; Gemini calls `search_memory` and answers accurately in under 500 tokens.
2. **Cross-Agent Handoff:** One CLI agent completes an architecture refactor and records a `handoff` memory under `project:dharana`. Another agent starts a task, queries `search_memory(project="dharana", memory_types=["handoff"])`, and resumes with full constraints and pending items.
3. **Temporal Truth & Historical Audit:** A service migrates from SQLite to PostgreSQL. Asking for the current DB returns only the active PostgreSQL edge (`invalid_at IS NULL`). Asking for historical state with `as_of` returns the earlier SQLite edge linked to its migration episode.
4. **Progressive Drill-Down:** `search_memory` returns 5 compact summaries (~60 tokens each). Only hit #2 is needed, so the agent calls `get_episode(episode_id)` to pull the full redacted diff/snippet.

---

## 3. MCP Tool Contract (5-Tool Budget)

### Server Instructions
```text
Dharana provides persistent, temporally aware engineering memory shared across terminal coding agents and chat sessions. Memory is organized by project namespace and tracks current versus superseded decisions, bug root causes, architecture constraints, and session handoffs. Always pass the relevant project identifier when known, and retrieve compact search results before requesting full episode details.
```

### Tool Summary

| Tool Name | Purpose | MCP `ToolAnnotations` | OAuth Scope | Latency Target (p95) |
|---|---|---|---|---|
| `search_memory` | Hybrid semantic + keyword + graph search returning compact active (or `as_of`) facts and episode IDs | `readOnlyHint=true`, `destructiveHint=false`, `openWorldHint=false` | `dharana:read` | < 400 ms |
| `get_episode` | Lazy-loads full redacted source content and metadata for a specific `episode_id` | `readOnlyHint=true`, `destructiveHint=false`, `openWorldHint=false` | `dharana:read` | < 150 ms |
| `get_project_timeline` | Returns chronological milestones, handoffs, and state transitions over a time window | `readOnlyHint=true`, `destructiveHint=false`, `openWorldHint=false` | `dharana:read` | < 350 ms |
| `record_memory` | Persists a distilled decision, bug fix, architecture note, or handoff into the async reconciliation pipeline | `readOnlyHint=false`, `destructiveHint=true`, `openWorldHint=false` | `dharana:write` | < 250 ms (async ack) |
| `invalidate_fact` | Marks a fact/edge as superseded or incorrect with a reason while preserving audit history | `readOnlyHint=false`, `destructiveHint=true`, `openWorldHint=false` | `dharana:write` | < 300 ms |

### Tool Input/Output Contracts

#### 1. `search_memory`
- **Inputs:**
  - `query` (`string`, required): Natural language question or technical keyword query.
  - `project` (`string`, optional): Lowercase project slug (`^[a-z0-9][a-z0-9-]{0,62}$`). Omit to search across all projects owned by caller.
  - `memory_types` (`array[enum]`, optional): Subset of `decision | bug_fix | architecture | handoff | command | preference`.
  - `as_of` (`string`, RFC 3339 date-time, optional): Point-in-time historical query. Defaults to current active facts (`invalid_at IS NULL`).
  - `limit` (`integer`, 1–15, default `5`).
- **Output:** Compact JSON object containing `results[]` (`fact_id`, `fact`, `project`, `memory_type`, `valid_from`, `invalid_at`, `source_agent`, `episode_id`, `relevance_score`), `total_matched`, `truncated`, and `next_hint`.
- **Hard Payload Cap:** Max 2,500 estimated tokens.

The structured result includes all fields. Text previews retain the fact,
fact ID, source agent and episode ID. The estimate counts four UTF-8 bytes
per token across both representations. `total_matched` counts verified
candidates before the response limit. `truncated` also covers shortened
previews. Historical intervals include the start and exclude the end.

#### 2. `get_episode`
- **Inputs:**
  - `episode_id` (`string`, required): ULID/UUID returned by `search_memory` or `get_project_timeline`.
- **Output:** `episode_id`, `project`, `title`, `content` (redacted), `memory_type`, `source_agent`, `tags`, `status`, `created_at`, `processed_at`, `truncated`.
- **Hard Payload Cap:** Max 4,000 estimated tokens.

#### 3. `get_project_timeline`
- **Inputs:**
  - `project` (`string`, required): Target project slug.
  - `since` (`string`, RFC 3339, optional): Start of window (default: 14 days ago).
  - `until` (`string`, RFC 3339, optional): End of window (default: now).
  - `memory_types` (`array[enum]`, optional).
  - `limit` (`integer`, 1–30, default `15`).
- **Output:** Reverse-chronological list of compact episode summaries and state changes with `episode_id`, `title`, `memory_type`, `source_agent`, `created_at`, and `status`.

#### 4. `record_memory`
- **Inputs:**
  - `project` (`string`, required): Project slug (auto-created for owner if valid slug).
  - `title` (`string`, required, max 140 chars).
  - `content` (`string`, required, max 12,000 chars): Distilled factual summary—never raw terminal logs.
  - `memory_type` (`enum`, required): `decision | bug_fix | architecture | handoff | command | preference`.
  - `source_agent` (`string`, optional, default `"unknown"`): e.g. `agy`, `codex`, `gemini-web`.
  - `tags` (`array[string]`, optional, max 10 items).
  - `idempotency_key` (`string`, optional, max 128 chars).
- **Output:** `{ "episode_id": "...", "status": "queued" | "duplicate", "redactions_applied": 0 }`.

#### 5. `invalidate_fact`

Pass the opaque fact ID from search. Supply a nonblank reason. Future
cutoffs return `INVALID_ARGUMENT`. Repeating a manual invalidation returns
the initial cutoff and preserves the original reason.

- **Inputs:**
  - `fact_id` (`string`, required).
  - `reason` (`string`, required, max 500 chars).
  - `invalid_at` (`string`, RFC 3339, optional, default: current UTC timestamp).
- **Output:** `{ "fact_id": "...", "status": "invalidated", "invalid_at": "..." }`.

### Structured Error Contract
All validation, authz, or domain failures return MCP tool error payloads (`isError=True`) with `{ "error_code": "...", "message": "...", "recovery_hint": "..." }`—never raw stack traces.

---

## 4. Non-Functional Requirements & Quality Targets

| Metric | Target | Verification |
|---|---|---|
| `search_memory` p95 latency | < 400 ms | Integration load test + Prometheus histogram |
| `get_episode` p95 latency | < 150 ms | Direct Postgres PK lookup |
| `record_memory` ack p95 latency | < 250 ms | Sync DB commit + queue push; async extraction |
| Async ingestion lag p95 | < 15 s | Worker queue latency metric |
| Recall@5 (Eval Benchmark) | > 85% | `tests/evals/` 50+ multi-session engineering dataset |
| Temporal Conflict Accuracy | > 95% | `tests/evals/` sequential state-change benchmark |
| Token Efficiency | < 800 tokens avg / query | Eval harness measurement (>85% reduction vs raw transcripts) |
