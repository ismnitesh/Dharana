---
name: write-adr
description: Create or update an Architecture Decision Record (ADR) in docs/adr/ using MADR format whenever making a non-trivial design, dependency, database schema, protocol, or security decision in Dharana. Skip for routine bug fixes or minor refactors that do not alter architecture.
---

# Write Architecture Decision Record (ADR)

## When to Invoke
- Adding or replacing a core library, database, queue, or identity provider.
- Changing MCP tool contracts, OAuth 2.1 flows, or tenant isolation rules.
- Choosing between competing implementation approaches with meaningful tradeoffs.

## Procedure
1. List existing files in `docs/adr/` to determine the next sequential 4-digit number (`NNNN`).
2. Copy the structure from `docs/adr/0000-template.md` into `docs/adr/NNNN-kebab-case-title.md`.
3. Fill in concrete sections:
   - **Context:** Real constraints and why the decision is needed now.
   - **Decision:** Unambiguous technical choice referencing affected modules.
   - **Alternatives Considered:** At least two realistic alternatives with specific reasons they were rejected.
   - **Consequences:** Both positives and tradeoffs/mitigations.
4. Add a link to the new ADR in `docs/README.md` under **Architecture Decision Records**.
5. If this ADR supersedes an earlier one, update the earlier ADR's `Status` line to `Superseded by ADR-NNNN` (do not delete historical ADRs).
