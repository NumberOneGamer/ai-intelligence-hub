# Cloudflare architecture

```
Telegram --HTTPS POST /webhook (secret header)--> Worker (Python) --D1 binding--> D1 (aih-bot)
                                                     |  \--fetch--> api.telegram.org (answerPreCheckoutQuery, sendMessage, ...)
Cron (*/5) -----------------------------------> Worker scheduled() -> maintain()
```

Code: `telegram-bot/cloudflare/`
- `src/entry.py` routes `POST /webhook`, `GET /health`, and `scheduled`.
- `aihbot_worker/webhook.py` validates and dispatches. `billing.py` holds the Phase 5 rules on D1. `outbox.py` runs Telegram side effects. `cron.py` runs maintenance. `db.py` is the only D1 access layer.
- `migrations/0001_init.sql` is the schema.

## Webhook rules
POST only. 503 if the secret or token is not configured (fail closed). 403 on a wrong secret (constant-time compare). 413 over 256 KB. 400 on bad JSON or missing `update_id`. `update_id` is claimed in `processed_update` first: a finished update returns 200 "duplicate"; an in-flight one returns 503 so Telegram retries; a claim older than 120 s is taken over. Any D1 or Telegram failure releases the claim and returns 500 so Telegram resends. 200 is returned only after the work is durably done.

`pre_checkout_query` is answered inside the same request (Telegram allows 10 s). `successful_payment` is applied by one atomic batch (see below).

## Money path without transactions
D1 offers `batch()` as the atomic unit. Every effect statement is gated on `billing_payment.fulfilled_at IS NULL` for the charge being processed, and the last statement sets `fulfilled_at`. A second delivery, a concurrent one, or a re-delivery under a new `update_id` finds the gate closed and changes nothing. `UNIQUE(telegram_charge_id)` and `UNIQUE(payload)` are a second line of defence. No manual BEGIN/COMMIT is used.

Known limit: the membership change is computed from a read taken just before the batch (no interactive transaction). An admin action on the same user inside that few-millisecond window is the only race left. Admin actions are not ported yet, so it cannot happen today.

## Cron
One trigger (`*/5 * * * *`): sync plan, expire invoices (<=100), expire memberships (<=50) and queue REVOKE, run outbox (<=8 jobs, lease 120 s, backoff, 8 attempts then FAILED with an audit row), prune `processed_update` (7 days) and `job_run` (200 rows). One `job_run` row per run records result and D1 counters.

## Isolation
The research engine is untouched and not part of the worker. SQLite code in `telegram-bot/aihbot` is kept (not deleted); production DB is D1.
