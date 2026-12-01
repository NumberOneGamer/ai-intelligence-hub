# Database migration guide (SQLite -> D1)

Schema: `migrations/0001_init.sql` (wrangler migrations dir). It ports `bot_user` and all `billing_*` tables with their triggers and indexes, and adds `processed_update`, `job_run`, `schema_migrations`, a `fulfilled_at` column on `billing_payment`, and a partial unique index allowing one PENDING invoice per user.
Content tables (`tool`, `claim`, `workflow`, `resource`, `premium_preview`) and `bot_pref*`, `bot_event` are NOT in the migration yet.

Local apply and check (done in Phase 11): `uv run pywrangler d1 migrations apply aih-bot --local`: 31 commands OK, and the integration run exercised the result.
Adding a migration: new numbered file, never edit an applied one.

## Data export (designed, tested on a fixture, never run on real data)
```
python scripts/export_sqlite_to_d1.py SOURCE.db OUT.sql
```
Opens the source read-only. Refuses on failed `integrity_check`, `foreign_key_check`, duplicate charge ids, or PAID rows without a charge id. Prints per-table counts. Sets `fulfilled_at = paid_at` for PAID/REVIEW/REFUNDED history so old payments stay closed.
Import into an EMPTY D1 (after migrations): `uv run pywrangler d1 execute aih-bot --remote --file OUT.sql`, then compare `SELECT count(*)` per table with the printed counts. D1 limits: 100 KB per SQL statement, 100 bound params; very large audit tables should be split into several files.
Do the cutover with the bot stopped, so no payment lands in SQLite after the export.
