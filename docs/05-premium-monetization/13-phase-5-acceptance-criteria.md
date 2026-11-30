# 13 Phase 5 acceptance criteria

Overall: PARTIAL. PASS means the bounded offline statement only, never live proof.

| ID | Criterion | Status | Evidence/limit |
|---|---|---|---|
| P5-01 | Phase 4 audit and integration | PARTIAL | Existing provider/content seam tested by Access.test_content_seam; baseline 88 regression tests pass. Owner acceptance, complete audit and live payment handler integration not established. |
| P5-02 | Configurable plan | PASS (offline) | TransportAndConfig.test_plan_config_no_default_price; Payments.test_snapshot_plan_price; plans.sync_plan. No final price selected. |
| P5-03 | Stars invoice | PARTIAL | Payments.test_invoice_pending_before_api, test_invoice_shape; TransportAndConfig.test_stars_fields_single_chat. Parameter generation and wrapper only, no bot purchase flow. |
| P5-04 | Precheckout validation | PARTIAL | Payments wrong user/currency/amount/payload/expiry cases pass. No running handler or real deadline proof. |
| P5-05 | Successful payment verification | PARTIAL | Payments.test_success_activates and mismatch tests. Source authentication relies on future trusted Telegram transport routing, not yet wired. |
| P5-06 | Idempotence | PARTIAL | Payments.test_duplicate_success, duplicate charge tests. Single-worker service proof only, no durable incoming-update inbox. |
| P5-07 | Payment persistence | PARTIAL | Immutable payment and rollback tests. Unmatched and second-charge records require fuller recoverable storage. |
| P5-08 | Transactional activation | PASS (offline) | Payments.test_db_failure_rolls_back_then_retry and test_success_activates; payment, membership, entitlement, audit and outbox share one transaction. |
| P5-09 | Renewal | PASS (offline) | Memberships.test_before_expiry_renewal and test_after_expiry_renewal. Manual period renewal only, pending owner decision. |
| P5-10 | Expiration | PARTIAL | Memberships.test_expiration_repeated and expiry-time check pass. No deployed scheduler. |
| P5-11 | Cancellation | PASS (offline) | Memberships.test_cancellation_keeps_access. No refund and no auto-renewal; owner approval needed for live model. |
| P5-12 | Backend entitlement | PARTIAL | Access.test_content_seam, Memberships.test_expiry_time_check_without_job. Actual app keeps NoEntitlements until approved. |
| P5-13 | Channel provisioning | PARTIAL | Access link, correct-user join, forwarded-link denial and API failure tests. Real Telegram NOT VERIFIED. |
| P5-14 | Access revocation | PARTIAL | Access.test_expired_removed; Refunds.test_complete_with_fixture_policy. Product refund consequence undecided, fixture is not policy. |
| P5-15 | Reconciliation | PARTIAL | Access reconciliation tests pass for known users. Unknown members, backend corruption repair, pagination and scheduling incomplete. |
| P5-16 | Refund workflow | PARTIAL | Refunds 8 tests, all mocked. No approved policy, user request UI or ambiguous-result recovery completion. |
| P5-17 | Payment support | PASS (mocked) | Foundations.test_paysupport_bot, existing command routing regression. Support destination remains owner configuration. |
| P5-18 | Admin authorization/audit | PARTIAL | Unauthorized wrapper and direct-service grant/process tests; audit append-only. Trusted in-process API only, authenticated UI deferred. |
| P5-19 | Security tests | PARTIAL | 71 Phase 5 tests include adversarial cases; no exhaustive audit, fuzzing, concurrency or live abuse proof. |
| P5-20 | Lifecycle tests | PARTIAL | Offline lifecycle service tests pass; no end-to-end Phase 4 Telegram payment route. |
| P5-21 | Migrations | PASS (temporary SQLite) | Foundations.test_migration_idempotent and TransportAndConfig.test_file_migration_preserves_user. Production migration NOT VERIFIED. |
| P5-22 | Recovery procedures | PARTIAL | Document 10 distinguishes supported outbox retry from missing durable receipt/refund recovery. |
| P5-23 | Configuration and secrets | PARTIAL | 8 transport/config tests and existing secret tests pass. No real secrets used. Startup rights helper is not wired. |
| P5-24 | Documentation | PASS (bounded scope) | 14 requested files supplied, explicit partial status and limitations. This does not assert every requested feature completed. |
| P5-25 | No Phase 6+ | PASS | Integrity.test_no_publishing_code, no content publishing or dashboard additions. |

Live invoices, precheckout, Stars receipt, refund and channel operations: NOT VERIFIED. No token used. No real membership activated.
