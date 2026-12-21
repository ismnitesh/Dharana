---
title: Limits and glossary
group: Reference
order: 16
---
Use small summaries and follow source identifiers only when additional context matters.

## Input limits

Project slugs contain up to 63 lowercase letters, digits or hyphens and start with a letter or digit. A title is limited to 140 characters, content to 12,000 and tags to 10 entries. An idempotency key can contain up to 128 characters. The gateway also applies a 64 KiB request body limit.

## Result limits

The project timeline returns 15 entries by default and accepts 1–30. Episode responses use an estimated 4,000-token budget. Check `truncated` before assuming a source is complete. Search defaults to five results, accepts 1–15 and caps the response at 2,500 estimated tokens.

## Terminology

- **MCP** — the Model Context Protocol used to discover and invoke tools.
- **Episode** — a saved source entry with a unique ID and recording time.
- **Fact** — a claim derived from an episode that may later be superseded.
- **Provenance** — the link from an answer to its source entry.
- **Idempotency** — the ability to repeat a submission without creating another copy.
- **Dead letter stream** — a queue for failed jobs that need operator attention.
- **DLP** — data loss prevention, including detection and masking of secret patterns.
