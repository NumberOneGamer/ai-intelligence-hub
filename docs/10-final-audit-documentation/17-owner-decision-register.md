# 17 Owner decision register

Consolidated from [Phase 9 doc 02](../09-launch-growth/02-dependency-and-owner-decision-register.md), Phase 8 owner items, and Phase 10 findings. Priority: P1 blocks any paid launch, P2 blocks a later stage, P3 can wait. All statuses are PENDING OWNER APPROVAL unless noted. No status was changed in Phase 10. A recorded "delegated" value counts as PROPOSED until the owner confirms it where money or customers are affected.

| ID | Priority | Topic | Current recorded value | Options | Recommendation | Business impact | Technical impact | Blocks launch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| OD-02 | P1 | Price in Stars | 250 per 30 days (proposed) | 150, 250, 350, 500 | confirm 250, test in private beta | revenue | `billing_plan` value, env | Yes |
| OD-06 | P1 | Refund policy | recorded: full refund for duplicate, non-delivery, technical failure, legal; change of mind reviewed within 7 days | stricter, looser | keep; build flow and L-04 first | dispute and account risk | refunds disabled by default | Yes |
| OD-07 | P1 | Terms and privacy | draft, placeholders, no legal review | publish, or get review | qualified review, fill legal name and contact | legal exposure | `/terms` text | Yes |
| OD-08 | P1 | Billing history on deletion | open | delete all, or keep minimal billing record | keep minimal record, say so | privacy, tax | schema | Yes |
| OD-11 | P1 | Support response promise | Phase 1: 24h; terms draft: 3 business days | none, best effort, numeric | best effort until he confirms capacity | trust | none | Yes |
| OD-14 | P1 (Stage B) | Hosting and budget | none chosen | VPS, free tier, home machine | one small VPS | cost | deployment | Yes |
| OD-22 | P1 (admin) | Owner Telegram numeric id | not supplied | supply | supply (not secret) | admin usable | `AIH_ADMIN_USER_IDS` | Yes for admin |
| OD-01, 03, 04, 05 | P2 | Plan name, 30-day duration, manual renewal, cancellation behavior | recorded as delegated | | confirm together with OD-02 | clear offer | config | Confirm |
| OD-12 | P2 | Launch geography | "global" | global, restricted | get legal view before public | tax, consumer law | none | Stage C |
| OD-26 | P2 | ADRs 0003, 0004, 0006, 0009, 0010, 0012, 0013, 0015, 0016 | PROPOSED | accept or reject | accept as written except 0004: decide before Stage C | records current design | none | 0010, 0012, 0013 before Stage C; 0015 before live publishing; 0016 before dashboard exposure |
| OD-16 | P2 | Admin lockout design (P8-F09) | open | per account+IP with CLI unlock, accept | per account+IP with CLI unlock | admin safety | small | before dashboard exposure |
| OD-18 | P2 | UNCERTAIN publication reconciliation | no action exists | build operator action | build | wrong or duplicate posts | small | before live publishing |
| OD-09 | P3 | Public cadence | 3 per week (Phase 1 says 7) | 2, 3, 5, 7 | 3, skip rather than post unverified | capacity | none | No |
| OD-10 | P3 | Premium cadence | up to 2 per week (Phase 1 says daily) | 1, 2, 3 | 2, no number promised | refund driver | none | No |
| OD-13 | P3 | Affiliates and sponsorship | none | none, disclosed only | none at launch | trust | none | No |
| OD-15 | P3 | LLM spend cap | 0 (ADR 0008) | keep, raise | keep 0 | cost | none | No |
| OD-17 | P3 | May ADMIN grant free Premium (P8-F15) | yes in code | yes, no | no, owner only | revenue leakage | small | No |
| OD-19 | P3 | At-most-once bot replies | at-most-once | keep | keep | correctness | small | No |
| OD-20 | P3 | Git author email exposure; history rewrite | open, destructive | leave, or rewrite before going private | decide before changing repo visibility; Phase 10 did not rewrite history | privacy | none | No |
| OD-21 | P3 | CI | none | add basic test workflow | add | quality | small | No |
| OD-23 | P3 | Beta group | none | name 3 to 5 testers | do | feedback | none | Stage B |
| OD-24 (new) | P3 | Per-component `AIH_DB` defaults differ; publishing CLI defaults to in-memory | open | unify default | unify in a later engineering phase | prevents silent split databases | small | No |
| OD-25 (new) | P3 | Add pyproject/requirements-free runner or root test script | none | add | add | onboarding | small | No |

Decisions the owner already made this session (from the session facts supplied to Phase 10): Phase 4 accepted; approval at 01:31 covered the Phase 7 editors/approve decision only (the code matches: EDITOR cannot approve). Phases 5 to 9 are not accepted.

## Owner answers recorded 2026-12-01 (01:53 and 01:54 Cairo)

Source: the owner's own WhatsApp messages, recorded in [11/01](../11-owner-policies/01-owner-answers-2026-12-01-monetisation-support-hosting.md). These are owner answers, not assistant proposals.

| ID | Owner answer | New status |
| --- | --- | --- |
| OD-02 Price | "سعر حلو" (nice price) to the 250 Stars / 30 days proposal | **CONFIRMED: 250 Stars per 30 days.** Code still has no default price and no real-Stars purchase has been tested |
| OD-06 Refund policy | write it after Phase 10 | **DRAFTED** ([02](../11-owner-policies/02-refund-policy-draft.md)); not approved, not implemented; refund execution still disabled by default |
| OD-07 Terms and privacy | research and write them | **DRAFTS v2** ([03](../11-owner-policies/03-terms-of-service-draft.md), [04](../11-owner-policies/04-privacy-policy-draft.md)); not lawyer-reviewed; placeholders remain |
| OD-11 Support promise | "24 ساعة" | **CONFIRMED: reply within 24 hours.** Replaces the earlier "3 business days" wording |
| OD-14 Hosting | "مجاني" (free) | **CONFIRMED: free only.** Free options researched and one recommended ([05](../11-owner-policies/05-free-hosting-research.md)); nothing created |
| OD-27 (new) | "@M4vx_1" as the support account | **CONFIRMED: @M4vx_1, shown to members**, with the owner's acceptance that it is his personal account |

Second answer, 02:01 Cairo ("أعمل recommended و أنا موافق عليه", approving the recommendations):

| ID | Owner answer | New status |
| --- | --- | --- |
| OD-08 Billing history on deletion | approved the recommendation | **OWNER APPROVED: keep a minimal billing record after a deletion request and say so in the privacy text.** The retention period is still open |
| OD-09 Public cadence | approved the recommendation | **OWNER APPROVED: 3 posts per week, Mon/Wed/Fri, 15:00 Cairo; skip rather than post unverified** |
| OD-10 Premium cadence | approved the recommendation | **OWNER APPROVED: up to 2 research posts per week, no number promised in the terms** |
| OD-26 ADRs | approved the recommendation | **OWNER ACCEPTED as written: 0003, 0006, 0009, 0010, 0012, 0013, 0015, 0016.** ADR 0004 stays Proposed, and so does anything needing hosting or legal input |

Documentation acceptance only: no launch, deployment, outreach or code change follows from it.

Still open after these answers: legal name, country and contact address; governing law; legal review of terms, privacy and refund policy; data retention periods; the change-of-mind refund window; hosting choice and account creation; owner numeric Telegram id (OD-22); `/terms` and `/paysupport` wiring; real-Stars test.

