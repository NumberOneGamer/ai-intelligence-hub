# Phase 7 report: Admin and Analytics

Status: delivered for owner review. NOT accepted. Nothing deployed, nothing published. All test data SYNTHETIC.

## 1. Executive summary
A server-rendered admin dashboard (`admin-dashboard/aihadmin`, Python 3.10 standard library, no JavaScript, no new dependency) with login, four roles, audited actions, user and membership management, payments and refunds visibility, content and editorial views, publishing management, analytics with a 56-entry metric dictionary, health and alerts, audit viewer and capped exports. State changes go only through the Phase 5 and 6 services. 126 new tests pass and the 159 + 81 + 84 existing tests still pass. Acceptance: see section 28 (PASS where evidenced, PARTIAL or NOT VERIFIED otherwise). No real data exists, so no real metric is displayed.

## 2. Repository audit scope
Repo at HEAD 22a2407 before this phase. Existing: research-engine (aih), telegram-bot (aihbot: AdminService, MembershipService, RefundService, billing audit), publishing (aihpub: PublishingService, AdminPublishingService, pub_history). Stack: Python 3.10, SQLite, unittest.

## 3. Phase 4 dependency assessment
ACCEPTED by the owner at 01:01 on 2026-12-01 (recorded in commit 22a2407). Bot never run against real Telegram (mocked tests).

## 4. Phase 5 dependency assessment
NOT accepted. PARTIAL: billing services and mock tests only. Refund policy and payment-update recovery are open. Live Stars payments NOT VERIFIED.

## 5. Phase 6 dependency assessment
NOT accepted. Publishing built and tested with mocks, disabled by default (`AIH_PUB_ENABLED` unset). Owner answers (editors = owner only, publishing authorised in principle with a separate OK per post, repo public until phases finish) are in docs/06-channel-publishing/17.

## 6. ADR review
Accepted: 0001, 0002, 0005, 0007, 0008, 0011, 0014 (owner-delegated 2026-12-01 where noted in the ADRs). Proposed: 0003, 0004, 0006, 0009, 0010, 0012, 0013, 0015. This phase adds 0016 (Proposed). No ADR status was changed. Missing decisions: dashboard hosting and HTTPS, MFA, retention, refund policy, whether editors may approve in the dashboard.

## 7. Architecture decisions
Doc 01 and ADR 0016: stdlib WSGI, SQL reads, writes through services, additive `admin_*` tables.

## 8. Dashboard implementation
14 pages (doc 01 navigation map). Every page renders in tests for the owner role, and routes were smoke-run on an empty file (doc 18).

## 9. Authentication and authorization
Doc 02, 03. scrypt, server-side sessions, CSRF, rate limit, RBAC at the backend. Telegram widget NOT VERIFIED.

## 10. Role and permission matrix
Generated table in doc 03.

## 11. User management
Doc 04. Numeric id search, detail, notes. No usernames stored.

## 12. Membership management
Doc 05. Grant, suspend, reinstate with reason and confirmation.

## 13. Payments and refunds
Doc 06. Stars only, no conversion. Refund processing disabled. Live behaviour NOT VERIFIED.

## 14. Content and editorial management
Doc 07. Read only on research data.

## 15. Publishing management
Doc 08. Through services; live publishing disabled and NOT VERIFIED.

## 16. Channel analytics
Delivery counts from pub_* only. Subscribers, views and engagement UNAVAILABLE.

## 17. Business and membership analytics
Doc 10. Computed and tested on synthetic rows. No real history.

## 18. Research analytics
Doc 11. Record counts, not quality scores.

## 19. System health and alerts
Doc 12. Database check real. Worker components UNKNOWN. No external notifier.

## 20. Audit logs
Doc 13. Append only, redacted, filterable.

## 21. Reporting and exports
Doc 14. Fixed columns, caps, CSV formula safety, audited.

## 22. Privacy and data governance
Doc 15. Draft; retention and legal review open.

## 23. Database changes
Doc 16. Nine additive `admin_*` tables, triggers, indexes. No existing table altered.

## 24. Security review
Tested: CSRF, stored and reflected XSS, SQL injection strings across list pages, open redirect, path traversal, security headers, cookie flags, rate limit, session fixation, last-owner protection, no secrets in pages. Not done: external penetration test, MFA, HTTPS termination, secret scanning of git history beyond this commit. Self-review only.

## 25. Performance review
Synthetic 20,000 users and 10,000 payments: paged lists, overview, analytics under 5 s in total and a capped export under 3 s on the build machine. No requirement figure was found to compare against, and real load is NOT VERIFIED.

## 26. Test results with exact counts
```
admin-dashboard   python3 -m unittest discover -s tests   Ran 126 tests ... OK
telegram-bot      Ran 159 tests ... OK
publishing        Ran 81 tests ... OK
research-engine   Ran 84 tests ... OK (skipped=13, unchanged)
```
Per file: test_auth 23, test_rbac_users 26, test_finance 20, test_editorial_analytics_health 32, test_web_security_perf 25.
Smoke run (loopback, empty db): check-config ok; init-db ok; create-owner printed a one-time password; second create-owner refused; GET / returned 303 to /login with CSP, X-Frame-Options DENY and nosniff; GET /login 200; AIHADM_HOST=0.0.0.0 refused at startup.

## 27. Synthetic versus real data verification
`admin_meta.data_origin` is UNSET, PRODUCTION, OFFLINE_TEST or SYNTHETIC and is shown on every page and export. Tests use only SYNTHETIC in-memory databases. Only the OWNER can change the origin, with reason and confirmation, and cannot set it back to UNSET. No fake users or payments are created by the dashboard code. Test helpers insert synthetic rows only inside test databases. No production database was touched or exists here.

## 28. Acceptance criteria matrix
| ID | Result | Evidence |
| --- | --- | --- |
| P7-01 | PASS | Repo audited at HEAD 22a2407; services and tables mapped (report sec 2) |
| P7-02 | PASS | Phase 4 ACCEPTED (commit 22a2407); Phase 5 PARTIAL, Phase 6 mocked only, not accepted (report sec 3-5) |
| P7-03 | PASS | ADR statuses listed; none changed; ADR 0016 added as Proposed |
| P7-04 | PARTIAL | Password login, sessions, rate limit tested (test_auth.py 23). Telegram widget NOT VERIFIED against real Telegram. No MFA |
| P7-05 | PASS | Backend._need on every call; test_rbac_users.py, direct-URL 403 tests |
| P7-06 | PASS | 4 roles, matrix generated from code, role-change tests |
| P7-07 | PARTIAL | Overview reads real database rows (tests with synthetic rows). No production data exists, so nothing real is displayed |
| P7-08 | PASS | 56 metrics, doc 09, test that every computed metric is defined |
| P7-09 | PASS | UsersMemberships tests; no usernames exist by design |
| P7-10 | PASS | grant, suspend, reinstate via AdminService, tested |
| P7-11 | PASS | payments list/detail, classification, hiding tested (test_finance.py) |
| P7-12 | PARTIAL | Review steps work through RefundService. Processing disabled by design (no client, policy PENDING). Live refunds NOT VERIFIED |
| P7-13 | PASS | Content library list and detail render on synthetic tools; read only |
| P7-14 | PASS | Editorial queue and edit/submit through PublishingService, tested |
| P7-15 | PARTIAL | Approve, schedule, retry, cancel through services, tested with mocks. Live publishing NOT VERIFIED and disabled |
| P7-16 | PARTIAL | Delivery counts from pub_* only. Subscribers and engagement UNAVAILABLE (no data source). Channel stats NOT VERIFIED |
| P7-17 | PARTIAL | Computed and tested on synthetic data. No real history, so no real figure |
| P7-18 | PASS | Research counts from research tables; record counts only, not quality scores |
| P7-19 | PARTIAL | DB check real; bot, worker and expiry components UNKNOWN (no heartbeats wired) |
| P7-20 | PASS | append-only audit, viewer and filters tested |
| P7-21 | PASS | CSV/JSON export, caps, formula safety, audit, permissions tested |
| P7-22 | PARTIAL | Doc 15 written as a draft; retention and legal review are open owner decisions |
| P7-23 | PARTIAL | Additive idempotent schema, smoke init-db on empty file. Migration on a populated production database NOT VERIFIED |
| P7-24 | PARTIAL | CSRF, XSS, SQLi, open redirect, headers, rate limit tests pass. No external penetration test (out of scope) |
| P7-25 | PASS | Hand-computed expectations in test_finance.py and analytics tests |
| P7-26 | PARTIAL | 20,000 users and 10,000 payments synthetic: page queries under 5 s, export under 3 s. No stated requirement found to compare against; real load NOT VERIFIED |
| P7-27 | PASS | Doc 18, example env, README |
| P7-28 | PASS | 19 docs plus report in docs/07-admin-analytics/ |
| P7-29 | PASS | admin_meta data_origin shown as banner; all test data SYNTHETIC; UNSET default; owner-only change, tested |
| P7-30 | PASS | No Phase 8 functionality; no notifier, no marketing, no new tiers, no payment changes |

## 29. Known limitations
No MFA, no password reset flow, no session purge job, no retention job, no worker heartbeats, no external alerts, no aggregation schedule (computed per request), no charts, `wsgiref` server unsuitable for direct internet exposure, reads not audited, refunds cannot be processed.

## 30. Deferred decisions
Refund policy and processing; whether editors may approve; retention periods; MFA; hosting and HTTPS; heartbeat wiring in Phase 8 or later work; acceptance of ADRs listed in section 6.

## 31. Operational risks
Single SQLite file shared by bot, publisher and dashboard (lock contention under load, NOT VERIFIED). Lost-owner recovery is manual. UNKNOWN health may be mistaken for healthy if operators ignore it. Plan prices are proposed values.

## 32. Files created, modified, deleted
Created: `admin-dashboard/` (aihadmin package 16 files, 5 test files plus helpers, README.md, dashboard.env.example), `docs/07-admin-analytics/` (19 docs plus this report), `docs/decisions/0016-admin-dashboard-stdlib-wsgi.md`. Modified: `README.md` (one table row and a Phase 7 section). Deleted: none.

## 33. Deployment instructions
Doc 18. Not deployed. Do not expose the dashboard publicly without HTTPS and an access-controlled proxy.

## 34. Recommended next steps
Owner review of this report and ADR 0016; decide the open items in section 30; review phases 5 and 6 acceptance; then the owner decides the next phase. Phase 8 was not started.
