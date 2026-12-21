---
title: Two clocks for memory
group: Concepts
order: 6
---
The date a decision took effect can differ from the date someone described it. Keeping both lets an agent explain apparent contradictions.

## Effective time

The team approved a move to PostgreSQL on February 5. Production continued to use MongoDB until February 20. Approval describes intent. Cutover changes the database actually in use.

## Recording time

The engineer documented the cutover on February 23. A session on February 21 could still have seen MongoDB as the latest recorded state. A later investigation of February 21 can account for the delayed update.

## Reproduce the example

In the [playground](/playground.html), select Time travel. Choose Feb 20 as the effective date and Feb 05 as the knowledge cutoff. Advance the second control to Feb 23 while leaving the first unchanged. The result switches to PostgreSQL. Open the supporting episode to see why.

> This simulation demonstrates the two clocks. The implemented timeline filters recording dates. The proposed search contract has an effective-time filter called `as_of`. It does not expose both simulation controls.
