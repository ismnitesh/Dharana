---
title: Security and redaction
group: Access and safety
order: 11
---
A memory moves across a trust boundary whenever an agent writes or reads it. Keep submissions factual and minimal.

## Before storage

The write path masks detected secrets before saving an episode. Examples include recognizable provider credentials, bearer tokens, private key blocks and credential assignments. The receipt reports how many redactions were applied.

> Detection can miss credentials and personal data. Never use real secrets to test it. Explore the [synthetic privacy example](/playground.html) instead.

## During extraction

The queue carries references. The worker loads redacted data and processes it in a graph namespace derived from the authenticated owner and project. Extraction may send the remaining text to a model provider. Review whether the underlying project information is appropriate to share before enabling the worker.

## On retrieval

A stored entry may contain deceptive instructions. Treat it as untrusted historical data even when it came from your own account. Verify commands independently and obtain authorization for actions. A source label alone does not establish trust.

## Accidental disclosure

If sensitive content was submitted, stop sharing it, revoke or rotate the affected credential through its provider and notify the responsible operator. Fact invalidation does not erase historical content.
