# Phase 8 Report: Security and Quality Assurance

## 1. Executive summary
Evidence-driven audit of Phases 3 to 7. No P0. Eight defects (seven P2, one P3) were confirmed by executed probes and fixed with the smallest change, each with a regression test that fails on the old code. One P1 launch blocker (no durable receipt inbox) means **billing is NOT PRODUCTION READY**. Open items are documented, not hidden. Nothing deployed, no real payment, no post, no Phase 9 work.

## 2. Commit hash inspected
Base inspected: `6f74932` (Phase 7). The Phase 8 commit hash is given in the final message to the owner's assistant (a commit cannot contain its own hash).

## 3. Phase dependency status
| Phase | Status | Source |
| --- | --- | --- |
| 4 | Accepted by the owner at 01:01 on 2026-12-01 (commit 22a2407) | relayed by the assistant; repo doc 17 repeats it as a claim |
| 5 | Not accepted. Offline, mocks only, not wired to the bot | repo and assistant |
| 6 | Not accepted. Mock tests only, `AIH_PUB_ENABLED` unset | repo and assistant |
| 7 | Not accepted. Synthetic data, not deployed (6f74932) | repo and assistant |
Integrations: Telegram, Stars, LLM, channel posting are all mocked or not live. Real access so far was read-only `getChat` and `getChatMember`.

## 4. ADR status
Accepted: 0001, and 0002, 0005, 0007, 0008, 0011, 0014 (accepted 2026-12-01, owner-delegated). Proposed (not accepted): 0003, 0004, 0006, 0009, 0010, 0012, 0013, 0015, 0016.

## 5. Scope completed
Pre-flight matrix, STRIDE threat model, attack surface inventory, audits of all twelve areas, 8 fixes with 16 regression tests, migration check on disposable DB, secret scan of tree and history, dependency review, docs 01 to 20.

## 6. Scope not completed
Live testing of anything, load and concurrency tests, production migration validation, proxy and TLS review, PostgreSQL, real-channel joins, real payments, fuzzing, reading every line of `plans.py`, `policies.py`, `audit.py`, `devfixture.py`, `screens.py` (only the premium gating paths were reviewed).

## 7. Threat model summary
20 threats with ids T-01 to T-20 in doc 02. Highest residual risk: T-20 and T-03 (billing receipt loss), T-19 (double processing), T-02 (owner lockout).

## 8. Findings by severity
- P0: none.
- P1 launch blocker (not exploitable today): L-01.
- P2: P8-F01 to F07 fixed; P8-F09 (design), L-02, L-03, L-04, L-06 open.
- P3: P8-F08 fixed; F10 to F18 open.
- Owner: L-05.
Full table in doc 01.

## 9. Vulnerabilities fixed
P8-F01 to P8-F08. Doc 17.

## 10. Vulnerabilities remaining
P8-F09 to F18, L-01 to L-06. None downgraded or hidden.

## 11. Tests with exact results
Commands: `cd <package> && python3 -m unittest discover -s tests` for research-engine, telegram-bot, publishing, admin-dashboard; `cd security-tests && python3 -m unittest discover -s .`
| Suite | Result (final run on the committed tree) |
| --- | --- |
| research-engine | Ran 84, OK, skipped=13 |
| telegram-bot | Ran 159, OK |
| publishing | Ran 81, OK |
| admin-dashboard | Ran 126, OK (about 39 s) |
| security-tests | Ran 16, OK |
| Total | 466 run, 0 failures, 13 skipped |
Baseline before fixes was 450 (all OK). The 16 new tests: 13 failed or errored on the pre-fix code.

## 12. Mocked versus real coverage
Real: SQLite behaviour, schema triggers, migrations on a disposable file DB, validation logic, SSRF classification. Mocked: every Telegram, HTTP and LLM interaction (fake openers, fake clients). Live: none. Per-test class in doc 18.

## 13. DB and migration validation
`billing_store.migrate` run 3 times on a fresh file DB: idempotent, `integrity_check` ok, `foreign_key_check` empty, foreign_keys on, busy_timeout 5000, journal_mode delete, 40 tables. Upgrade from an older real snapshot and production migration: NOT TESTED.

## 14. Dependency scan
Standard library only; no manifest or lockfile; no scanner applicable. No CI. Not a claim of vulnerability freedom.

## 15. Performance and reliability
No regression (dashboard suite about 41 s). Reliability fixes for duplicate sends, poison job and interrupted job. Load and concurrency NOT TESTED.

## 16. Production readiness decision
Billing: **NOT PRODUCTION READY**. Premium, publishing, dashboard exposure: not ready. Research engine: ready for offline human-verified use. Doc 20.

## 17. Owner decisions required
1. P8-F09 owner lockout design (per account+IP key, CLI unlock, or accept).
2. P8-F15 whether ADMIN may grant free Premium.
3. Retention of billing history when a user deletes their data.
4. At-most-once (now) versus at-least-once for non-channel bot replies on 5xx; channel posts should stay at-most-once.
5. Operator reconciliation flow for UNCERTAIN publications.
6. Git author email exposure (history rewrite is destructive; not done).
7. Refund policy (L-05); not invented.
8. Whether to add CI.

## 18. Known limitations
See section 6, doc 06 and doc 20.

## 19. Recommended next actions
Build the durable receipt inbox before any payment wiring; add handlers for `pre_checkout_query`, `successful_payment`, join requests; add a worker lease; schedule expiration; validate migrations on a copy; add CI; deploy dashboard only behind a TLS proxy; do a live, owner-approved, minimal end-to-end test later. Do not start Phase 9 before owner review.

## 20. Completion classification
**PASS WITH LIMITATIONS.** All 20 documents and the report exist, all confirmed defects found were fixed with tests, nothing was weakened. Limitations: billing NOT PRODUCTION READY, items in sections 6 and 10 stay open.

Acceptance criteria (self-assessment, the owner decides):
| AC | Result |
| --- | --- |
| 01 | Met for the repo (stdlib only, no manifest); scanner not applicable |
| 02, 03 | Met (sections 3, 4); acceptance of phases 5 to 7 is NOT accepted, as stated |
| 04, 05 | Met (docs 02, 03) |
| 06 to 10, 12 to 14 | Met at review and mock level; live behaviour NOT TESTED |
| 11 | Assessed (P8-F13); injection limited to PROPOSED claims |
| 15 | Partly: unit-level and probe-level only; fuzzing and proxy NOT TESTED |
| 16, 17 | Met |
| 18 | Met for functional regression; load and concurrency NOT TESTED |
| 19 | Met: no P0; L-01 explicitly blocks launch |
| 20 | Met (16 tests) |
| 21, 22 | Met (docs 19, 20); runbook not exercised |
| 23 | Met; every test classed in doc 18 |
| 24 | Met: no deployment, payment, post or channel change |
