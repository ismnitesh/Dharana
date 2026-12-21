---
title: Memory recipes
group: Workflows
order: 13
---
Choose a memory type based on what the next agent should learn. Capture the outcome, the reason and a pointer to evidence.

## Bug fix

```json
{
  "project":"checkout-api",
  "memory_type":"bug_fix",
  "title":"Prevent retry charges",
  "content":"Reuse the payment attempt ID after a timeout. The retry test covers a lost response.",
  "tags":["payments","retry"]
}
```

For a regression investigation, filter the timeline by `bug_fix` and inspect the tests named in the source.

## Shift handoff

```json
{
  "project":"checkout-api",
  "memory_type":"handoff",
  "title":"Replica verification pending",
  "content":"Reports now read replicas. Compare settlement totals against the primary before rollout."
}
```

## Other categories

- **Architecture** describes how components connect. Include a dependency and its purpose.
- **Decision** explains why the team chose one design and when it took effect.
- **Command** records a reproducible invocation without credentials or machine-specific private paths.
- **Preference** describes a convention such as running focused tests before a full suite.

When a decision changes, record the new reasoning and cite the earlier episode. Keep the original entry available for future investigation.
