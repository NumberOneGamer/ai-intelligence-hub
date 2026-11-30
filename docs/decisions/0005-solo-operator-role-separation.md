# 0005 - Role separation when one person operates the project

- **Date:** 2026-11-30
- **Status:** Accepted 2026-12-01 (owner-delegated: the owner asked the assistant to decide what research can settle; see docs/06-channel-publishing/16-owner-delegated-decisions-2026-12-01.md)

## Context

Phase 1 defines no team. A four-eyes rule (different people for drafting, verifying and approving) may be impossible for a one-person operation with a 10 to 15 member target.

## Decision proposed

Roles (Researcher, Editor, Verifier, Approver, Owner) are separate **steps with separate recorded events**, not necessarily separate people. One human may hold several roles. Rules that still apply when one person holds all roles:

1. The AI Assistant can never approve, schedule, publish, suspend or archive.
2. Each gate (A, B, C in [07](../02-content-infrastructure/07-editorial-workflow.md)) is recorded as its own event with its own checklist.
3. The checklist for Gate B is completed after a pause of at least 4 hours after Gate A for the same item, so the final read is not the same sitting as the draft.
4. Evaluations with a conflict of interest need a second person; if none exists, they are published only as "Sponsored" or "Own product" without a score (see [05](../02-content-infrastructure/05-evaluation-and-rating-system.md) section 9).

## Consequences

- Fits the MVP team size (principle 11).
- Weaker independence than a team; the audit log and checklists are the control.
- When a second person joins, assign Verifier and Approver to different people (revisit when more than one human editor exists).
