# Backup and restore

- D1 Time Travel (7 days on Free) restores a database to a point in time: `wrangler d1 time-travel info|restore aih-bot --timestamp ...`. NOT VERIFIED here (needs a real database).
- Manual export: `wrangler d1 export aih-bot --remote --output backup.sql`. Keep it somewhere private; it contains user ids and payment references. Do this before every migration and weekly.
- Restore test: import the export into the staging database and compare counts. Do this once before relying on backups. NOT DONE in Phase 11.
- Payments are append-only (triggers) and audit is append-only, so a restore point just before a bad change loses at most the writes after it. After any restore, check that `billing_payment` rows with `status='PAID'` all have a membership time that matches, and re-run outbox (idempotent by dedupe key).
