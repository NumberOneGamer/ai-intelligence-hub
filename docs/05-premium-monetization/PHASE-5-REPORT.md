# PHASE 5 REPORT: Premium and monetization

Date: 2026-12-01. Overall: PARTIAL, offline foundations delivered, live integration blocked. Not production-ready.

## 1 Executive summary
Built independently testable billing foundations in the existing bot package. Kept checkout, migration and workers out of the running bot. Added /paysupport to its existing dispatcher. No Stars, real memberships, channel operations, content publication or real bot token use. No Phase 6 started.

## 2 Repository audit findings
Inspected structure, Phase 1 business baseline, all ADRs, Phase 4 core services, schema, transport, dispatcher, access/content seam and baseline tests. Read selected full Phase 3/4 design documents and searched earlier schemas and reports. The brief's exhaustive all-files/read-every-Phase-2-document audit was NOT completed before the initial draft code. This is a process limitation, not a completed audit claim. No claim of complete architectural validation is made. Earlier reports identify 13 research tools but no editorially publishable library; billing changes do not verify or publish research. Research-engine files and prior-phase docs are unchanged.

## 3 Phase 4 dependency assessment
88 baseline tests passed before changes. Existing EntitlementProvider is usable and its replacement is tested through AccessPolicy. However the Phase 4 report is mock evidence, not owner acceptance. A separate concurrent dev-bot test was outside this task; its process and token were untouched. No later result is inferred. Rather than build a parallel bot or enable money on an unaccepted dependency, completion is blocked at offline services. User's comment that the dev bot works is not blanket approval of every ADR or financial behavior.

## 4 Architecture decisions and ADR status
0001 Accepted in repo. 0002-0012 Proposed, not silently accepted. 0013 and 0014 are new Proposed records with options, recommendation and consequences. Reuse actual Python/SQLite seams temporarily, no new persistence stack. Manual renewal, exact duration, Stars price, join policy, refund consequences and retention all require owner review.

## 5 Implemented components
Offline Billing composition; explicit additive migration; plan config; invoice parameter builder and transport wrapper; precheckout service; receipt validation and transactional activation; membership/entitlement engine; outbox; short-lived identity-bound join-request links; known-user reconciliation; controlled refund state machine with no default policy; allowlisted admin services; /paysupport. Full command purchase flow and account billing screens are NOT implemented. Existing free functionality stays unchanged.

## 6 Database changes
Eight billing tables in billing_schema.sql, indexes, FK relationships, unique constraints, immutable payment fields and append-only audit triggers. Same database connection, no user duplication. No automatic Phase 4 migration. Only temporary synthetic test databases were migrated. Billing Telegram IDs deliberately outlive deleted profiles; retention is unresolved and live integration blocked.

## 7 Stars integration
Current official documentation consulted, see document 02 for observed source URLs. XTR, empty provider token, one price line, opaque unique payload, single-chat forwarding behavior, payer/currency/amount/record checks. No default business price and no fixed USD conversion. Monetary wrappers have no automatic retry on ambiguous submission. Precheckout deadline wrapper timeout 8s, no claim of real 10s delivery proof.

## 8 Membership and entitlement lifecycle
UTC server expiry. Early renewals extend old expiry, late renewals start at now. Cancellation preserves paid access and is not a refund. Backend entitlement checks clock on every read. State meanings/transitions in document 04. Expiration cycle is repeatable, but no worker is scheduled or deployed. Automatic recurring billing is not implemented.

## 9 Channel access
Mocked provisioning/join/revocation and known-user reconciliation. Join requests bound to both stored link and payer Telegram ID. No permanent link. Actual bot admin rights and Telegram behavior NOT VERIFIED. Bot cannot enumerate all channel members with this implementation. Single-worker only; race/recovery and link cleanup gaps documented.

## 10 Refund/support
Refund requests/review/approval/process states, admin identity, immutable original payment. Only Telegram True allows completion. Timeout/5xx ambiguous outcome remains PROCESSING and cannot be blindly retried. No production refund policy exists: execution requires a supplied approved policy plus explicit enable flag. Synthetic policy exists only in tests. /paysupport provides billing issue guidance with no credentials requested. No claim that a refund was made.

## 11 Security controls
Unique charge/reference/payload, exact identity validation, parameterized SQL, transaction rollback, entitlement time checks, admin allowlists in both facade and privileged services, append-only audit, redacted errors, no token retrieval. No network admin endpoint is exposed. Remaining high-risk gaps: durable incoming receipt inbox, acknowledgment correctness, external outcome ambiguity and concurrency. These block launch.

## 12 Test results
Commands actually executed:
```
cd telegram-bot && python3 -m unittest discover -s tests
159 run, OK, 0 failures, 0 errors, 0 skipped
cd research-engine && python3 -m unittest discover -s tests
84 run, OK, 0 failures, 0 errors, 13 skipped
```
71 new Phase 5 tests: Payments 24/24, Memberships 12/12, Access 11/11, Refunds 8/8, Foundations 8/8, TransportAndConfig 8/8. Existing 88 bot regressions pass. Research engine: 71 executed/pass, 13 need uncommitted evidence archive. Every Telegram call mocked; no real payment record was fabricated for demonstration. Tests are evidence for services, not a full production lifecycle.

## 13 Live verification
NOT VERIFIED: real Stars invoice, actual precheckout timing, receipt delivery, refunds, links, joins, channel removal, startup channel rights, deployment, production migration, prolonged operations. No credentials used. Visual bot-client verification NOT VERIFIED. Separate Phase 4 dev test is not Phase 5 payment evidence.

## 14 Acceptance matrix
See 13-phase-5-acceptance-criteria.md below. Mixed offline PASS and PARTIAL; overall PARTIAL, not complete or launch-ready.

## 15 Known limitations
No exhaustive mandatory audit completion; no live payment dispatcher or account billing UX; no durable incoming update inbox; no deployment/maintenance scheduler; no approved refund policy; unknown external outcomes cannot always be resolved; no multi-worker lease; at-least-once notifications may duplicate; known-user reconciliation limited to 200 without cursor; no automatic backend corruption repair; current privacy/delete text must change before billing rollout; final legal terms and explicit consent flow missing.

## 16 Deferred decisions
Owner Phase 4 acceptance and ADR review; production persistence; Stars price; exact fixed-day versus calendar-month duration; manual versus recurring renewal; terms; refund entitlement ledger/policy; retention/deletion; support contact/staffing; private channel identity/rights; approved test/launch plan. None is inferred from permission to implement Phase 5.

## 17 Operational risks
If payment receipts are acknowledged before persistence, money may move without membership: do not wire this into the current poller. Outbox solves post-commit work, not receipt loss. Refund confirmation followed by failed local commit needs verified reconciliation, never a guessed completion. SQLite single-writer and missing concurrency leases rule out multiple workers. Channel access can lag backend expiry during API outages. See document 10 for bounded recovery guidance.

## 18 Files created/modified/deleted
Created: billing.py, billing_store.py, billing_schema.sql, dbtx.py, timeutil.py, audit.py, plans.py, payments.py, membership.py, provisioning.py, outbox.py, refunds.py, admin.py, tests/test_billing.py, premium.env.example, ADRs 0013-0014 and all 14 documents in this directory.
Modified: config.py, telegram.py, policies.py, screens.py, handlers.py; tests/test_handlers.py, tests/test_telegram_app.py, tests/test_phase_integrity.py; root and bot README. Deleted: none. store.py and app.py unchanged. No research-engine or old phase documentation rewrite.

## 19 Deployment
Do not deploy paid membership. Existing free bot may run only with premium config unset. Config.require_token explicitly refuses premium startup. No production DB migration or channel configuration done. Example env is reference only. See document 12 for acceptance/integration/verification prerequisites.

## 20 Recommended next steps
Review Phase 4 acceptance and ADRs 0013-0014; decide policy/price/terms; complete the missing audit and receipt recovery design, then implement/test remaining Phase 5 routing and supervision under explicit continued Phase 5 scope. Run separately authorized Telegram test-environment checks before any launch. STOP here. Phase 6 requires explicit review and authorization.
