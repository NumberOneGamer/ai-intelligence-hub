# Rollback guide

1. Code: `wrangler rollback` (or deploy the previous commit). The schema is additive, so older code keeps working.
2. Back to polling: `python scripts/webhook_ops.py delete --execute` (keeps pending updates), then start the old poller. The poller needs the SQLite file; any payment recorded only in D1 since cutover must be exported back by hand. Prefer fixing forward unless D1 is the failing part.
3. Bad migration: restore with Time Travel (BACKUP_AND_RESTORE.md) or apply a new corrective migration. Never edit an applied one.
4. Stuck outbox: failed jobs stay `FAILED` with an audit row. Fix the cause, then `UPDATE billing_outbox SET status='PENDING', attempts=0 WHERE outbox_id=?`.
Money rule: never delete or edit a payment row (triggers block it). Corrections go through REVIEW and an owner decision.
