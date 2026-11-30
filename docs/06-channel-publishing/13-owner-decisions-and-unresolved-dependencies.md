# 13 Owner decisions and unresolved dependencies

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
| D6-11 | Channel identities | Public + private Premium channels under the owner's control; bot as admin with post rights | not configured | Pending | Create/configure channels |
| D6-12 | Production publishing | Disabled by default; enable only after acceptance | `AIH_PUB_ENABLED=false` default | Pending | Explicit authorization |
| D6-13 | Editorial staffing | Human editor/approver identities (admin allowlist) | unset | Pending | Name editors |

## ADR review (3.7): 0001 Accepted (business foundation). 0002-0014 remain **Proposed**: none was silently accepted
by this phase; where Phase 6 code runs on Proposed stacks (SQLite, bot transport, admin ids) it does so provisionally,
as Phases 3-5 did, without converting the ADRs. No ADR was superseded. 0015 (publishing foundations) added as
Proposed. Blocking ADRs for production: 0004/0006 (persistence), 0013/0014 (billing policies).

## Unresolved dependencies carried from Phase 5
Phase 5 is PARTIAL (offline foundations): no real Stars payment, no real Premium channel operation, payment flow not
wired to the bot, no durable receipt inbox, no acknowledgment/recovery design, no scheduled expiration worker, no
multi-worker coordination, no approved refund policy, no final price/terms. Phase 6 does not depend on any of these:
it publishes to configured channels and reads no billing state at runtime beyond read-only boundary checks. Paid
production publishing stays disabled until the owner resolves the register above.
