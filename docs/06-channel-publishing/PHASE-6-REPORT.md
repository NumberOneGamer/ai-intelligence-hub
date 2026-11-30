# PHASE 6 REPORT: Channel & Publishing System

Date: 2026-12-01. Overall: foundations delivered, mocked tests only, production publishing disabled. Not live. No real content published.

## 1 Executive summary
Built the Phase 6 publishing backend in a new `publishing/` package: editorial pipeline with human-approval
enforcement, Phase 3 evidence-based eligibility, strict PUBLIC/PREMIUM routing, scheduling and queue processing,
idempotent Telegram publishing with honest ambiguous-outcome handling, corrections, channel health checks,
service-level admin foundations, 81 new mocked tests (all pass), full documentation. Nothing was published: no bot
token was used, no real channel touched, `AIH_PUB_ENABLED` never set. Phase 4 formal acceptance remains PENDING;
Phase 5 remains PARTIAL; ADRs 0002-0015 remain Proposed.

## 2 Audit scope and findings
Audited actual repo state before coding: full file inventory; Phase 1 baseline; Phase 2 docs set and lifecycle
enums; Phase 3 engine modules (db, claims, enums, drafts, schema), tests and all 13 tool JSON exports; Phase 4 bot
modules (content, access, config, telegram, handlers, screens, admin seam) and tests; Phase 5 billing modules
(plans, payments, membership, provisioning, refunds, outbox, billing schemas) and report; ADRs 0001-0014; schemas
and migrations; deployment config. Verified the brief's claimed research state against the committed exports:
13 tools, 27 sources, 49 claims (42 PROPOSED, 5 UNKNOWN, 2 DISPUTED, 0 VERIFIED), all tools editorial RESEARCHING,
12 UNVERIFIED + 1 DISPUTED - matches the brief. `research.db` itself is gitignored (not committed); the exports are
the available source of truth. Baseline tests before changes: bot 159 OK, engine 84 OK (13 skipped).

## 3 Phase 4 dependency and acceptance status
Phase 4 report is mock-based; a limited dev-bot manual session was reported by the owner. Formal acceptance is
recorded as **PENDING** until the owner explicitly approves. Phase 6 distinguishes: functionality demonstrated in a
dev bot (partial checklist), tested via mocks (this phase's additions), verified against the real Telegram API
(nothing in this phase), accepted by the owner (Phase 1 baseline only).

## 4 Phase 5 dependency and completion status
Phase 5 is **PARTIAL** (offline billing foundations; live integration blocked). Gate checks performed: current
Phase 5 code inspected (1); actual interfaces verified - entitlement read path `billing_entitlement` +
`billing_membership`, never written (2); the missing pre-code repo audit completed here (3); payment receipt
durability/recovery remains a documented Phase 5 gap, not expanded by this phase (4); entitlement interface verified
as read-only for publishing (5); PUBLIC/PREMIUM publishing distinguished without bypassing access control (6);
Phase 6 cannot grant membership or modify payment history - enforced by the write guard and a static import scan (7);
unresolved dependencies documented in document 13 (8). No Phase 5 rewrite was done; no parallel billing built; paid
production publishing is not enabled.

## 5 ADR review and decision register
0001 Accepted. 0002-0014 individually reviewed: all remain **Proposed** (none silently accepted; none superseded;
none blocking Phase 6 foundations specifically). New ADR 0015 (publishing foundations) added as Proposed.
Historical ADR records preserved. Decision register with 13 owner decisions (D6-01..D6-13), all Pending, in
document 13.

## 6 Membership commercial defaults and approval status
Register keeps: plan "AI Insider" (one monthly-equivalent tier); reference hypothesis ~$4.99/month equivalent -
NOT a final Stars price, no USD-to-Stars conversion invented, no hardcoded price; 30 consecutive days UTC; manual
renewal (early extends, late restarts); cancellation keeps access until paid expiry. All Pending owner approval;
none exposed in any published text (nothing is published).

## 7 Refund and Terms status
Refund: recommended policy recorded in the register (full refund for duplicates, non-delivery, confirmed technical
failure, legal obligation; human review otherwise; states REQUESTED..FAILED per Phase 5). No refund policy is
approved; publishing never interferes with refunds and cannot leave Premium access via stale publication state
(publishing writes no entitlement rows; Phase 5 sync remains authoritative). Terms/Privacy: not written; required
before commercial launch; jurisdiction-specific legal review flagged.

## 8 Research Engine integration
`eligibility.py` reads Phase 3 `tool`/`claim`/`source` (read-only): editorial status, verification status, VERIFIED
unexpired description and pricing claims, critical DISPUTED claims, workflow REQUIRED-tool recursion, per-type
subject rules. Real-data test: committed exports produce an honestly empty queue.

## 9 Editorial workflow
Eleven-stage pipeline per document 02: selection, evidence validation, drafting (AI allowed), human editing,
quality review, audience assignment, human approval, scheduling, publishing, post-publication verification,
maintenance. AI never approves, schedules or publishes (PermissionError; tested).

## 10 Eligibility and evidence enforcement
Checks at approval time (document 03). PROPOSED/UNKNOWN/DISPUTED never presented as verified; no fake VERIFIED
records created; empty queue stays empty. Tests: unverified, disputed-critical, missing description/pricing, expired
pricing, nonexistent and duplicate subjects, comparison arity.

## 11 Public/Premium distribution
Backend-enforced audience routing (document 04). PUBLIC -> public channel (+ Premium only when editor sets
also_premium); PREMIUM -> Premium only. Missing/invalid audience BLOCKED. Tampered audience after approval cancels
the job. Premium channel id masked everywhere and rejected in bodies.

## 12 Telegram publishing architecture
Reuses Phase 4 `TelegramClient`; plain text only (no parse_mode); 4096 cap; outcome classification
SENT/RETRYABLE/UNCERTAIN/PERMANENT; message id + channel id + timestamps stored; corrections via editMessageText;
health via getMe/getChatMember. Current Bot API docs were NOT re-fetched this phase beyond the Phase 4/5 usage;
live behavior NOT VERIFIED.

## 13 Scheduling and queue
UTC storage, configurable planning timezone (validated IANA), future-time enforcement, reschedule/cancel,
dedupe-keyed jobs, missed-job catch-up, stale-RUNNING recovery, admin calendar view. Cadence intentionally
unresolved (register D6-08/D6-09).

## 14 Idempotency and recovery
Document 08: job dedupe key, atomic claim, per-target guard, no blind resend on ambiguous outcomes, bounded backoff
retries, crash recovery, partial multi-channel truth. Exactly-once is not claimed.

## 15 Maintenance and correction
Document 09: flag -> pause related -> correct/retract with full audit; EDIT_TELEGRAM corrections pushed to sent
messages; original records never overwritten.

## 16 DB changes
Six additive `pub_*` tables (document 11) with FKs, CHECKs, unique constraints, indexes, append-only history
triggers. Idempotent migration; no existing table altered; no payment/membership data touched.

## 17 Security controls
Backend-only authorization via the admin Telegram id allowlist; approval bound to version + live hash + audience;
audience block-on-invalid; body sanitization (tokens, invite links, internal markers, Premium id); history metadata
scrubbing; audited refusals; write guard isolating research/billing tables; config validation; no secrets committed.

## 18 Test results (exact counts, commands executed)
```
cd publishing && python3 -m unittest discover -s tests
Ran 81 tests in 0.310s -> OK (0 failures, 0 errors, 0 skipped)
cd telegram-bot && python3 -m unittest discover -s tests
Ran 159 tests -> OK (0 failures) [regression, unchanged]
cd research-engine && python3 -m unittest discover -s tests
Ran 84 tests -> OK (13 skipped, page archive not committed; unchanged)
```
81 new Phase 6 tests by suite: Editorial 11, Audience 10, Publishing 11, Scheduling 11, Security 12, Corrections 5,
Admin 7, Integration 14. Every Telegram call mocked.

## 19 Mock vs live status
Mocked: every test above. Live: nothing. NOT VERIFIED: real channel publishing, real bot permissions, real message
editing, real scheduling under a running worker, production migration, multi-process operation, real entitlement
interplay, visual appearance of posts.

## 20 Acceptance matrix
See 14-phase-6-acceptance-criteria.md. 24 PASS (mocked/offline scope as stated), 2 PARTIAL-adjacent items recorded:
P6-17 PARTIAL (boundary verified offline; live interplay NOT VERIFIED). No FAIL.

## 21 Known limitations
Text-only posts (no media); single-worker design (atomic claim tested, no multi-worker lease); no dashboard
(Phase 7); health checks are read-only snapshots; Bot API docs not re-fetched this phase; cadence/timezone/channel
identities undecided; SQLite single-writer limits concurrent workers; no exactly-once delivery possible.

## 22 Deferred decisions
D6-01..D6-13 (document 13): plan, price, duration, renewal, cancellation, refund policy, Terms/Privacy, cadences,
editorial timezone, channel identities, production publishing authorization, editorial staffing. Plus ADR answers
0002-0015 and Phase 4 formal acceptance.

## 23 Operational risks
Publishing to a real channel with a misconfigured id is a startup error, not a silent reroute. Ambiguous sends need
operator reconciliation; runbooks in documents 08/10. A leaked Premium channel id anywhere is a config incident;
masks reduce but do not eliminate exposure. Worker crashes mid-send rely on `recover_interrupted`. Real Telegram
rate limits at scale untested.

## 24 Files created/modified/deleted
Created: `publishing/aihpub/` (_deps, config, states, store, history, eligibility, templates, service, publisher,
worker, channels, corrections, admin, cli, schema.sql, __init__, __main__), `publishing/tests/` (helpers + 7 test
modules), `publishing/README.md`, `publishing/publishing.env.example`, `docs/decisions/0015-publishing-foundations.md`,
`docs/06-channel-publishing/` (01-14 + this report). Modified: root `README.md` (Phase 6 status note). Deleted: none.
No Phase 3/4/5 code or earlier docs modified.

## 25 Deployment instructions
Do NOT enable production publishing. Offline operation: `python3 -m aihpub --db PATH init-db`, `check`, `queue`,
`failed`. Migration: back up the DB, run init-db (additive, idempotent). Worker startup (only after explicit owner
authorization): set `AIH_PUB_ENABLED=true`, `AIH_BOT_TOKEN`, channel ids, `AIH_ADMIN_USER_IDS`; run `health` first;
then a supervised loop calling `worker-once` every `AIH_PUB_WORKER_POLL_SECONDS`. Safe shutdown: stop the loop;
in-flight RUNNING jobs are recovered by the next start. Recovery: `recover_interrupted`, `failures`, `retry_job`,
`resolve_uncertain`. Backups: the SQLite file before every migration and daily in production.

## 26 Next steps
Owner: answer ADRs 0002-0015 and D6-01..D6-13; formally accept or reject Phase 4; decide Phase 5 completion path
(receipt durability, expiration worker, refund policy, price, terms) before any paid publishing; create channels and
set the bot as admin; run an authorized test-environment verification of `health` and a first scheduled post.
STOP after Phase 6: no Phase 7 work started.
