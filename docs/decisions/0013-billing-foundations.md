# 0013 Billing foundations, not a paid deployment

Date: 2026-12-01
Status: Accepted 2026-12-01 by the owner (WhatsApp 02:01 Cairo: "أعمل recommended و أنا موافق عليه", approving the Phase 9 recommendation). Documentation acceptance only: it records the current implementation; nothing is deployed or exposed by it. Does not accept ADRs 0002-0012.

## Context
Phase 5 explicitly gates completion on Phase 4 acceptance. The existing implementation provides a small provider interface and same-file SQLite persistence, but its ADRs remain Proposed. Phase 4 report is mock evidence, not owner approval.

## Options
1. Stop all Phase 5 work until acceptance. Lowest risk, no tested foundations.
2. Implement offline additive services against actual seams, leave runtime wiring and migrations off. Recommended: useful tests without deciding production architecture.
3. Wire checkout now and infer acceptance from the next phase request. Rejected: conflicts with the explicit dependency gate.

## Proposed approach and consequences
Option 2. No new database, user profile, bot, framework or paid dependency. Explicit migration, offline composition, backend entitlement provider and mock-only tests. The running bot keeps NoEntitlements; only /paysupport is added. Premium configuration refuses run startup. SQLite remains a prototype assumption, not approval of its suitability for money. Owner must choose production persistence and acceptance before deployment. No irreversible data operation was run.
