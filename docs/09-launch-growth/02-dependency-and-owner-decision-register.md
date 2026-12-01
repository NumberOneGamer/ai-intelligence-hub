# 02 Dependency and owner decision register

## A. Dependency verification (Phases 3 to 8)

| Dep | Reported status | Independently verified in Phase 9 | Evidence | Remaining blockers | Launch impact |
| --- | --- | --- | --- | --- | --- |
| 3 Research engine | Delivered, 13 tools, 27 official sources, 49 claims (42 PROPOSED, 5 UNKNOWN, 2 DISPUTED, 0 VERIFIED), 84 tests | Code and 84 tests re-run: OK. Claim counts NOT re-queried (db not in repo). Evidence trustworthiness: structure enforced (quote rule, states) but no human has verified any claim | Phase 3 report, test run | No human verification, no live LLM run, no evaluations performed | **Blocks Premium and any claim of "verified" content** |
| 4 Bot | Accepted by owner 01:01, 159 tests | 159 tests re-run: OK. Commands present in code: start, help, search, categories, workflows, free, premium, membership, account, support, terms, paysupport. Not run against real Telegram by users | handlers.py, tests | Support contact unset, empty library | Free journey cannot show tools yet |
| 5 Payments | Partial, mocks only | Not wired to the bot. Phase 8 rates billing NOT PRODUCTION READY | Phase 8 L-01 to L-06 | Receipt inbox, worker lease, expiry worker, external-op recovery, migration validation, refund policy implementation | **Blocks any paid launch** |
| 6 Publishing | Mock only, switch off | 81 tests re-run OK. Channels exist and bot is admin (read-only verified earlier). No live post | doc 17 | UNCERTAIN reconciliation action, live test post (needs owner OK per post) | Blocks live publishing |
| 7 Admin and analytics | Synthetic only, not accepted | 126 tests re-run OK. Not deployed. Owner id not supplied for `AIH_ADMIN_USER_IDS` | Phase 7 report | TLS proxy, P8-F09 lockout decision, owner id | Admin ops not usable in production yet |
| 8 Security and QA | PASS WITH LIMITATIONS, commit f936698 | 16 regression tests re-run OK. Open: L-01 (P1), L-02, L-03, L-04, L-06, P8-F09 to F18 | Phase 8 report | See above | **Security gate for Stage C NOT satisfied** |

Acceptance state: Phase 4 accepted. Phases 5, 6, 7, 8 are NOT accepted by the owner.

## B. ADR status (from the files)

| ADR | Topic | Status | Blocks launch? |
| --- | --- | --- | --- |
| 0001 | Business foundation | Accepted | no |
| 0002 | Taxonomy adds design and education | Accepted (delegated) | no |
| 0003 | Friday deals and free resources | Proposed | no (do not run Friday deals until accepted) |
| 0004 | PostgreSQL persistence | Proposed | No for Stage A and B; **decide before Stage C** (SQLite single-file prototype today) |
| 0005 | Solo operator role separation | Accepted (delegated) | no |
| 0006 | Research engine stack | Proposed | no |
| 0007 | Claim evidence junction | Accepted (delegated) | no |
| 0008 | AI provider and spending guard | Accepted (delegated); cap default 0 | no |
| 0009 | Bot stack and content eligibility | Proposed | no |
| 0010 | Premium access abstraction | Proposed | Yes for Stage C (entitlement design) |
| 0011 | Bot data minimisation | Accepted (delegated) | no |
| 0012 | Bot polling transport | Proposed | Yes for Stage C (L-01 fix depends on the update-handling design) |
| 0013 | Billing foundations | Proposed | Yes for Stage C |
| 0014 | Premium access and policy gates | Accepted (delegated) | no |
| 0015 | Publishing foundations | Proposed | Yes before live publishing |
| 0016 | Admin dashboard stdlib WSGI | Proposed | Before exposing the dashboard |

Recommendation for all Proposed ADRs: accept 0003, 0006, 0009, 0010, 0012, 0013, 0015, 0016 as written, because they only record the current implementation and each has a stated "if rejected" path. Choose 0004 after the first month of real volume, but make the choice before Stage C. These are recommendations only. The owner has not accepted them.

## C. Owner decision register

"Delegated value" means the owner said on 2026-12-01 00:47 (WhatsApp, Arabic, "do these yourself, research what is right, I approve") and the assistant recorded a value in Phase 6 doc 16. The Phase 9 brief says earlier commercial ideas are proposals until the owner approves. So each delegated value is shown as **recorded, awaiting explicit confirmation** where money or customers are affected.

| ID | Decision | Current status | Options | Recommended | Business impact | Technical impact | Blocks launch |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OD-01 | Plan name and tiers | Delegated: one plan AI Insider | one plan, or add tiers | keep one plan | simplest support load | none | no |
| OD-02 | Price in Stars | Delegated: 250 Stars per 30 days. Not confirmed after the brief | 150, 250, 350, 500 | keep 250 only after owner confirms; test price during private beta | Reward about 3.25 USD per sale (0.013 USD per Star, Telegram terms 6.2.4) | config value `billing_plan` | **Yes** |
| OD-03 | Duration | Delegated: 30 days fixed | 30 days | 30 days | matches Telegram subscription period | none | Confirm with OD-02 |
| OD-04 | Renewal | Delegated: manual one-off, early renewal extends, late restarts | manual, native Telegram subscription | manual first | lower refund and complaint risk | no auto-charge code | Confirm |
| OD-05 | Cancellation | Delegated: stops reminders, access to expiry | same | same | clear terms | small | Confirm |
| OD-06 | Refund policy | Delegated: full refund for duplicate, non-delivery, technical failure, legal; change of mind reviewed within 7 days | stricter or looser | keep, but implement refund flow and L-04 recovery first | disputes can cost the bot account (Telegram terms 6.2.1 per doc 16) | refund processing disabled by default | **Yes** |
| OD-07 | Terms and privacy | Draft, no legal review, placeholders | publish as is, or review | get a qualified review; fill operator legal name and contact | legal exposure in EU/UK | `/terms` text | **Yes** |
| OD-08 | Data retention, billing history on deletion | Open (Phase 8 owner item 3) | delete all; keep minimal billing record for legal period | keep minimal billing record, say so in privacy text | privacy and tax | schema | **Yes** |
| OD-09 | Public cadence | Delegated: 3 per week Mon, Wed, Fri, 15:00 Cairo | 2, 3, 5, 7 | 3, and skip rather than post unverified | operator capacity | none | no (conflicts with Phase 1 daily plan) |
| OD-10 | Premium cadence | Delegated: up to 2 per week, no number promised | 1, 2, 3 | 2 | refund driver | none | no |
| OD-11 | Support response expectation | Conflicting (24h in Phase 1, 3 business days in terms) | none promised, "best effort", numeric | say "we reply as soon as we can, usually within a few days" only after owner confirms he can keep it | trust | none | **Yes** (terms placeholder) |
| OD-12 | Launch geography and restrictions | Open; "global" in Phase 1 | global, or exclude regions | start with Telegram users globally in private beta; get legal view before public | tax, consumer law | none | Yes for Stage C |
| OD-13 | Affiliate and sponsorship policy | Open (ADR 0003 pending); no affiliate relationships exist | none at launch; or disclosed only | none at launch | trust | none | no |
| OD-14 | Hosting and infra budget | Phase 1 baseline: about 5 to 10 USD per month; no host chosen | VPS, free tier, home machine | one small VPS, owner picks provider | cost | deployment | **Yes** for Stage B |
| OD-15 | LLM spend cap | Accepted default: 0 (ADR 0008) | keep 0 | keep 0 | cost | none | no |
| OD-16 | P8-F09 admin lockout design | Open | per account+IP key, CLI unlock, accept | per account+IP with CLI unlock | admin safety | small | before dashboard exposure |
| OD-17 | P8-F15 may ADMIN grant free Premium | Open | yes, no | no (owner only) | revenue leakage | small | no |
| OD-18 | UNCERTAIN publication reconciliation flow | Open | operator action | build operator action | wrong or duplicate posts | small | before live publishing |
| OD-19 | At-most-once vs at-least-once bot replies | Open | keep at-most-once for channel posts | keep | correctness | small | no |
| OD-20 | Git author email exposure; history rewrite | Open, destructive | leave, or rewrite before going private | decide before changing visibility | privacy | none | no |
| OD-21 | CI | Open | add or skip | add a basic test workflow | quality | small | no |
| OD-22 | Owner Telegram numeric id for `AIH_ADMIN_USER_IDS` | Not supplied | supply | supply (not secret) | admin works | env | Yes for admin |
| OD-23 | Beta group | Not defined | name testers | 3 to 5 people he knows | feedback | none | Stage B |

Only OD-02, OD-06, OD-07, OD-08, OD-11, OD-14 need real business authorization before Stage C. The rest can wait or be decided on the recommendation.

**Update 2026-12-01:** the owner answered on price, refund, terms, support and hosting. Answers and drafts: [11/01](../11-owner-policies/01-owner-answers-2026-12-01-monetisation-support-hosting.md). The consolidated register is [10/17](../10-final-audit-documentation/17-owner-decision-register.md).

**Approved 2026-12-01 02:01 Cairo** ("أعمل recommended و أنا موافق عليه", approving the recommendations): OD-08 keep a minimal billing record and say so in the privacy text; OD-09 3 posts per week, Mon/Wed/Fri, 15:00 Cairo, skip rather than post unverified; OD-10 up to 2 research posts per week, no number promised. ADRs 0003, 0006, 0009, 0010, 0012, 0013, 0015, 0016 accepted as written; 0004 stays Proposed. Record: [11/01](../11-owner-policies/01-owner-answers-2026-12-01-monetisation-support-hosting.md).

