# 13 Owner decisions and unresolved dependencies

**Update 2026-12-01 (owner-delegated):** D6-01 to D6-10 were decided on the owner's delegation, with sources, in
[16](16-owner-delegated-decisions-2026-12-01.md); the table below is the original Phase 6 snapshot. D6-07 is a draft
([15](15-terms-and-privacy-draft.md)) pending legal review. D6-11, D6-12 and D6-13 were answered by the owner on 2026-12-01; see [17](17-owner-answers-channels-editors-publishing-switch.md).

## Decision register (all Pending owner approval; none is production config)

| ID | Decision | Proposed value | Repo value now | Status | Required owner action |
|----|----------|----------------|----------------|--------|-----------------------|
| D6-01 | Plan | One plan "AI Insider", monthly-equivalent only | `billing_plan` seeded only from config; no live plan | Pending | Approve plan shape |
| D6-02 | Price | Phase 1 hypothesis ~$4.99/month equivalent; exact Stars amount configurable, not fixed | no price stored; config refuses startup with premium set | Pending | Review Stars economics, set exact Stars amount |
| D6-03 | Duration | 30 consecutive days UTC, not calendar month | `duration_days` config default 30 (Proposed) | Pending | Confirm fixed-day duration |
| D6-04 | Renewal | Manual; early renewal extends expiry; late renewal restarts; no automatic recurring billing | implemented offline in Phase 5 membership engine | Pending | Confirm manual renewal model |
| D6-05 | Cancellation | Stops renewal reminders; access until paid expiry; not a refund; payment history preserved | implemented offline Phase 5 | Pending | Confirm |
| D6-06 | Refund policy | Full refund: duplicate payments, non-delivery, confirmed technical failure, legal obligation; change of mind: human review, never refused where law requires | state machine exists offline; NO default policy callback | Pending | Publish a written refund policy |
| D6-07 | Terms & Privacy | Owner-reviewed terms before commercial launch (product, benefits, duration, Stars pricing, renewal, cancellation, refunds, support, interruptions, privacy, retention, deletion, consumer rights); flag jurisdiction-specific legal review | not written; placeholder texts only | Pending | Draft + review, legal check for international audience |
| D6-08 | Public cadence | Recommend 3-4 high-quality posts/week (Phase 1 daily vs Phase 2 3-4 unresolved) | no cadence enforced | Pending | Decide cadence |
| D6-09 | Premium cadence | Based on ability to deliver meaningful research; no daily promises | none | Pending | Decide |
| D6-10 | Editorial timezone | Configurable, UTC storage; no final timezone assumed | `AIH_PUB_TIMEZONE` default UTC | Pending | Pick planning timezone |
| D6-11 | Channel identities | Public + private Premium channels under the owner's control; bot as admin with post rights | not configured | Answered 2026-12-01 (see 17) | Done by owner; ids verified read-only |
| D6-12 | Production publishing | Disabled by default; enable only after acceptance | `AIH_PUB_ENABLED=false` default | Authorized 2026-12-01 (see 17); no post without separate per-post OK | Per-post owner OK |
| D6-13 | Editorial staffing | Human editor/approver identities (admin allowlist) | unset | Answered 2026-12-01: owner only (see 17) | Provide owner's numeric Telegram id |

## ADR status update (2026-12-01, owner-delegated)
Accepted on the owner's delegation, because each rests on the Phase 2 brief, his stated rules or a verified source:
0002 (Phase 2 brief requires 11 categories), 0005 (project is one operator), 0007 (resolves Phase 2 R-6 technically),
0008 (matches his zero-paid-API rule), 0011 (data minimisation), 0014 (policy values now decided in doc 16; production
remains gated). Still Proposed: 0003, 0004, 0006, 0009, 0010, 0012, 0013, 0015 (stack, persistence, hosting and
foundation choices that research cannot settle), and Phase 4 formal acceptance stays PENDING.

## ADR review (3.7, original Phase 6 snapshot): 0001 Accepted (business foundation). 0002-0014 remain **Proposed**: none was silently accepted
by this phase; where Phase 6 code runs on Proposed stacks (SQLite, bot transport, admin ids) it does so provisionally,
as Phases 3-5 did, without converting the ADRs. No ADR was superseded. 0015 (publishing foundations) added as
Proposed. Blocking ADRs for production: 0004/0006 (persistence), 0013/0014 (billing policies).

## Unresolved dependencies carried from Phase 5
Phase 5 is PARTIAL (offline foundations): no real Stars payment, no real Premium channel operation, payment flow not
wired to the bot, no durable receipt inbox, no acknowledgment/recovery design, no scheduled expiration worker, no
multi-worker coordination, no approved refund policy, no final price/terms. Phase 6 does not depend on any of these:
it publishes to configured channels and reads no billing state at runtime beyond read-only boundary checks. Paid
production publishing stays disabled until the owner resolves the register above.
