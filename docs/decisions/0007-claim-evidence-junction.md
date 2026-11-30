# 0007 - Claim-evidence junction resolves Phase 2 item R-6

- **Date:** 2026-11-30
- **Status:** Accepted 2026-12-01 (owner-delegated: the owner asked the assistant to decide what research can settle; see docs/06-channel-publishing/16-owner-delegated-decisions-2026-12-01.md)

## Context

Phase 2 doc 12 item R-6 notes a tension: the verified-claim uniqueness constraint (one VERIFIED claim per tool and field) versus the evidence model, where one claim may need several sources and one source may support several claims. The brief requires resolving the implementation implications without destroying the original evidence model.

## Decision proposed

Keep claims and sources as in Phase 2 and add a `claim_evidence` junction table: one row per (claim, source, excerpt, role). A claim's VERIFIED state still sits on the claim, guarded by a partial unique index on (tool_id, field_path) where state = VERIFIED. Evidence rows are append-only; corrections supersede the claim, never edit history.

## Consequences

- The Phase 2 evidence model survives unchanged; the junction only makes the many-to-many explicit.
- A reviewer sees every quote behind a claim in one query, and contradictory evidence can be attached with role CONTRADICTING instead of deleting anything.
- The uniqueness guarantee moves into the database (partial unique index) instead of application code, so a buggy writer cannot create two VERIFIED claims for the same field.
- Phase 2 documents were not edited; this ADR records the additive change.

## If rejected

Return to the Phase 2 text and design a different resolution with the owner; the junction table can be dropped without touching the claim and source tables.
