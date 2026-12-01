# Operations runbook

Daily check (manual, no paid alerting): 
- `GET /health` is ok.
- Latest cron: `SELECT * FROM job_run ORDER BY run_id DESC LIMIT 5;` expect `ok=1` every 5 minutes; `summary_json` carries D1 counters.
- Stuck money: `SELECT payment_id,status,created_at FROM billing_payment WHERE status IN ('REVIEW') OR (status='PENDING' AND expires_at < strftime('%Y-%m-%dT%H:%M:%SZ','now'));`
- Outbox: `SELECT status,count(*) FROM billing_outbox GROUP BY 1;` any FAILED needs a look (audit event `OUTBOX_FAILED`).
- Audit failures: `SELECT * FROM billing_audit_event WHERE event_type IN ('PAYMENT_REVIEW','PAYMENT_UNMATCHED','PAYMENT_DUPLICATE_CHARGE','PRECHECKOUT_REJECTED') ORDER BY audit_id DESC LIMIT 20;`
- Dashboard: Workers & Pages > aih-telegram-bot > Metrics (requests, errors, CPU), D1 > Metrics (rows read/written vs daily limits).
Telegram retries on 5xx, so a short outage self-heals; `getWebhookInfo` shows `pending_update_count` and `last_error_message`.
REVIEW payments: money moved but the update did not match our record. No Premium is granted. The owner decides (grant manually or refund). Refund flow is not ported.
