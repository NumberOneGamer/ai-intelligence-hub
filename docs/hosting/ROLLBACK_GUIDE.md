# Rollback guide

1. Code: `wrangler rollback` (or deploy the previous commit). The schema is additive, so older code keeps working.
2. Back to polling: `python scripts/webhook_ops.py delete --execute` (keeps pending updates), then start the old poller. The poller needs the SQLite file; any payment recorded only in D1 since cutover must be exported back by hand. Prefer fixing forward unless D1 is the failing part.
3. Bad migration: restore with Time Travel (BACKUP_AND_RESTORE.md) or apply a new corrective migration. Never edit an applied one.
4. Stuck outbox: failed jobs stay `FAILED` with an audit row. Fix the cause, then `UPDATE billing_outbox SET status='PENDING', attempts=0 WHERE outbox_id=?`.
Money rule: never delete or edit a payment row (triggers block it). Corrections go through REVIEW and an owner decision.

## Production switch rollback (real bot, prepared Dec 1, 2026)

Resources: Worker `aih-telegram-bot`, D1 `aih-bot-production` (4232bce6-2bd1-461a-b6f3-4da62237a039). Billing is OFF (no price var).

Before switching, record the real bot's current state: `getWebhookInfo` (url must be empty if the old bot polls) and `getMyCommands` per scope.

Rollback, in order:
1. `deleteWebhook` for the real bot (no `drop_pending_updates`, so queued updates reach the old bot). Webhook and getUpdates polling cannot coexist; deleting the webhook is what lets the old poller work again.
2. Restart the old polling bot on its host (host and command: NOT KNOWN as of this writing, to be filled in by the owner).
3. Optionally `wrangler delete --env production` or leave the Worker idle (it does nothing without a webhook; its cron only runs maintenance).
4. Production D1 keeps data written while live; it is separate from the old bot's own database.
Check: `getWebhookInfo` shows an empty url, the old bot answers /start.
