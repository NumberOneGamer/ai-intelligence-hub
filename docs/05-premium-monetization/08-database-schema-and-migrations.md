# 08 Database schema and migrations

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

`billing_store.migrate(conn)` is an explicit additive migration, separate from Phase 4 open_db. It creates billing_plan, billing_payment, billing_membership, billing_entitlement, billing_refund, billing_access_provisioning, billing_audit_event and billing_outbox. No second SQLite file or duplicated user profile. A bot_meta version marker records phase5-001. New installs and repeated migrations are tested, as is preservation of a Phase 4 user in a temporary file.

FKs connect payment-plan, membership-plan, refund-payment and provisioning-membership. Telegram IDs on durable billing records deliberately have no FK to deletable bot_user: deleting preferences cannot destroy financial history. This choice needs retention/privacy approval before enabling payments. There is no production data migration or PostgreSQL implementation.

Unique constraints: internal reference, payload, charge ID, one membership per Telegram ID, one Premium entitlement per ID, one active plan, one live refund request per payment and outbox dedupe key. Indexes support status/expiry/user queries. Payment identity and charge mutations are restricted by triggers; payment deletion is prohibited; audit is append-only.

Migration is transactional for DDL but the version marker commits separately. No automatic rollback/down migration is provided: preserve payment/audit data and restore a tested backup only under a reconciled recovery plan. SQLite PRAGMA foreign_keys must be enabled by the shared connection; open_db does that. Multi-process migration locking and schema drift checks require further work.
