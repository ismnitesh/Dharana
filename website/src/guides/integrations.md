---
title: Connect an agent
group: Workflows
order: 12
---
Use the same project slug and authenticated user when moving between tools. This guide describes the connection requirements. End-to-end certification of individual clients is planned.

## Local verification

Start with [MCP Inspector](/docs/first.html) and the loopback gateway. Verify the three available tools before troubleshooting an agent. A successful health probe alone does not establish permission.

## Terminal clients

For Codex, Claude Code or agy, check that the client supports Streamable HTTP and your identity provider flow. Use the gateway address reachable from that client. Start with read access, list recent decisions and request write permissions only when the agent needs to save a summary.

## Hosted clients

Gemini web and other remote clients cannot use a gateway on your computer’s loopback address. Hosted HTTPS deployment and client onboarding are roadmap items. The static website is a separate service and cannot answer MCP calls.

## Handoff checklist

1. Record a short decision with a recognizable title and source label.
2. Start a fresh session with the same identity.
3. Ask the second agent to inspect the latest project timeline and retrieve the source by ID.
4. Compare both the retrieved ID and the answer with the original record.
