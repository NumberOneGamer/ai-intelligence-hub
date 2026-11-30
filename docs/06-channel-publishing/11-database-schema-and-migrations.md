# 11 Database schema and migrations

Phase 6 adds six tables to the shared SQLite file (`publishing/aihpub/schema.sql`), additive only, all `pub_*`:

- `pub_publication(publication_id, content_type, subject_json, title, body, audience, also_premium,
  content_version, body_sha256, approval_status, status, scheduled_at, published_at, created_by, created_at, updated_at)`
- `pub_approval(approval_id, publication_id FK, reviewer_id, approved_version, body_sha256, audience, evidence_json,
  quality_json, notes, status, approved_at, created_at)` - partial unique index: one ACTIVE approval per publication
- `pub_target(target_id, publication_id FK, target_type, channel_id, status, telegram_message_id, attempts,
  attempted_at, published_at, last_error)` - UNIQUE(publication_id, target_type)
- `pub_job(job_id, publication_id FK, dedupe_key UNIQUE, scheduled_at, status, attempts, max_attempts,
  next_attempt_at, last_attempt_at, completed_at, last_error, created_at, updated_at)`
- `pub_history(history_id, publication_id FK, ts, actor_type, actor_id, event_type, metadata_json)` - append-only
  via UPDATE/DELETE triggers
- `pub_correction(correction_id, publication_id FK, previous_version, corrected_version, reason, action,
  reviewer_id, telegram_message_id, status, created_at, corrected_at)`

FKs, CHECK constraints on every enum and length, unique constraints where duplicates are risks, indexes on
(status, scheduled_at) and (status, next_attempt_at). All state transitions validated in the service layer.

Migration: `python3 -m aihpub --db PATH init-db` (or `store.open_db`), idempotent `CREATE TABLE IF NOT EXISTS`,
validated by tests (`test_migration_is_additive_and_idempotent`, file-backed roundtrip). Back up the database before
any production migration. No historical payment or membership data is touched: publishing migrations create only new
tables, and the write guard makes billing/research writes impossible from this package.
