# 01 Launch readiness audit

Phase 9. Repository inspected at commit `f936698` (Phase 8, branch main). Date: 2026-12-01. Evidence labels used everywhere in Phase 9: **Verified** (re-run or re-read in Phase 9), **Reported** (a repo document says so, not re-checked), **Mocked**, **Live**, **NOT VERIFIED**.

## Verdict

**BLOCKED for any commercial launch. READY FOR OWNER AUTHORIZATION only for Stage A (internal validation) preparation.** Nothing is launched, deployed, posted, sold or sent.

## What was actually re-verified in Phase 9

| Check | Result | Class |
| --- | --- | --- |
| research-engine tests | Ran 84, OK, skipped 13 | REAL UNIT (re-run) |
| telegram-bot tests | Ran 159, OK | REAL UNIT and MOCKED (re-run) |
| publishing tests | Ran 81, OK | MOCKED (re-run) |
| admin-dashboard tests | Ran 126, OK | synthetic data (re-run) |
| security-tests | Ran 16, OK | REAL UNIT (re-run) |
| Total | 466 run, 0 failures, 13 skipped | matches Phase 8 |
| Telegram fee facts (0.013 USD reward per Star, up to 21 days hold) | Present in the live Developer Terms 6.2.4 | Verified from https://telegram.org/tos/bot-developers |
| Research database | `research.db` is not in the repository (gitignored). Claim counts below come from the Phase 3 report and exports, not from a database re-query | NOT VERIFIED in Phase 9 |
| Any live Telegram, Stars, LLM or channel-post behaviour | None exists except read-only getChat/getChatMember in Phase 6 | NOT VERIFIED |
| Deployment host | None exists | NOT VERIFIED |

## Mandatory launch blockers (brief section 2) checked one by one

| Blocker condition | Status | Evidence |
| --- | --- | --- |
| Unresolved P0 or P1 security vulnerability | **PRESENT**: P1 L-01 open | Phase 8 doc 01 |
| Payment events cannot be safely persisted and recovered | **PRESENT**: no durable receipt inbox, no `successful_payment` or `pre_checkout_query` handler, polling loop advances offset before handling | L-01 |
| Payment-to-membership activation not reliably idempotent | **NOT VERIFIED live**; offline services have idempotency tests (mocked), but the path is not wired to the bot | Phase 5 report, Phase 8 doc 06 |
| Premium access without valid entitlement | Bot runs with `NoEntitlements`, so no Premium access exists at all; real join-request flow is mocked | Phase 8 doc 07 |
| Expiration and revocation not reliable | **PRESENT**: no expiration worker deployed (L-03); read-time check exists | L-03 |
| Real channel access cannot be provisioned or verified | **PRESENT**: bot is admin in both channels (read-only verified), invite and join flow never run live | Phase 6 doc 17 |
| Critical migrations not validated | **PRESENT**: only disposable DBs (L-06) | Phase 8 section 13 |
| Privacy and customer terms missing | **PRESENT**: draft exists (Phase 6 doc 15), no legal review, placeholders for legal name, contact, governing law | doc 15 |
| Support process cannot handle payment problems | **PRESENT**: `AIH_SUPPORT_CONTACT` is not configured; `/support` shows a placeholder for billing support; no ticket log | policies.py, premium.env.example |
| No verified content for members | **PRESENT**: 0 VERIFIED claims, 13 tools UNVERIFIED (12) or DISPUTED (1) | Phase 3 report section 9 |

Eleven of eleven blocker categories are either present or not verifiable. None can be waived by marketing work.

## Existing documentation versus implementation (AC-02)

| Claim in docs | Reality |
| --- | --- |
| Phase 5 "premium and monetization" | Offline services and mocks only. Bot app does not import billing. |
| Phase 6 "channel and publishing" | Mock-only. `AIH_PUB_ENABLED` unset. Nothing posted. |
| Phase 7 "admin dashboard" | Synthetic data. Never on a real host. Needs TLS proxy. |
| Phase 4 bot | Accepted by owner. Tested with mocked Telegram only, never run against the real service in a user-facing way. Shows no tools because nothing is verified. |
| README says "ADRs 0002 to 0012 proposed" | Stale. Seven ADRs were accepted on owner delegation on 2026-12-01. README table line is out of date (see doc 02 for the real status). |

## Conflicts found between repo policies (owner must settle)

1. **Publishing cadence.** Phase 1 says one publication every day (7 per week). D6-08 (owner-delegated, 2026-12-01) says 3 per week public and up to 2 per week Premium. Phase 9 plans use D6-08 and flags this.
2. **Stars price.** D6-02 records 250 Stars per 30 days as an owner-delegated decision. The Phase 9 brief says not to invent an exact Stars amount. Phase 9 treats 250 Stars as the *recorded working value, awaiting the owner's explicit confirmation*, and prints no price in public copy until he confirms. See doc 02 item OD-02.
3. **Support response time.** Phase 1 says "within 24h". Terms draft says "[3 business days]". The brief forbids promising an SLA the operator cannot keep. Neither is promised in Phase 9 copy.
