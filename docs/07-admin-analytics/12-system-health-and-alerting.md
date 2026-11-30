# 12 System health and alerting

`/health` runs a real database read, `PRAGMA quick_check` and expected-table check (HEALTHY, DEGRADED, DOWN), then component rows. Components that need a worker heartbeat (bot, publishing worker, expiry job) report UNKNOWN because no worker is wired to `admin_heartbeat` in Phase 7. Heartbeat API: `health.record_heartbeat`. UNKNOWN is never shown as healthy.

Alerts (`admin_alert`): derived from conditions (ambiguous payments, open refunds, failed publication jobs, configuration errors, database failure and others), deduplicated by key with an occurrence count, resolved when the condition clears, acknowledged by ADMIN or OWNER (audited). There is no external notifier: no email, no Telegram message, no network code in `alerts.py` (tested). Alerts appear only on the dashboard.
