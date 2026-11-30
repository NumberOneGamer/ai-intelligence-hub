# 10 Operational runbook

Status: OFFLINE FOUNDATIONS ONLY. Live integration blocked.

Offline verification: run the test commands in document 11. Do not use a real token to test these foundations. Do not start a second poller beside the Phase 4 dev bot.

Future recovery requirements, not currently deployed procedures:
- Payment received but no membership: stop acknowledgement advancement, recover the original authenticated Telegram update, validate recorded fields and replay the service transaction. If update evidence is unavailable, investigate the Stars ledger and contact support; do not insert a fake payment or manually rewrite history. Durable inbox recovery is still blocked.
- Membership active but no invite: inspect provisioning failures and outbox. Fix rights or API availability, then use authenticated AdminService.retry_failed_outbox. Dedupe limits duplicate grants but notifications are at-least-once.
- Expired user still inside: backend read already denies entitlement. Check bot restrict rights, inspect failed REVOKE jobs and run an authorized reconciliation with repair. Do not tell the user removal succeeded until confirmed.
- Telegram outage: committed membership survives. Outbox backs off up to 8 attempts then FAILED. Inspect and explicitly retry after recovery. Notify/provision external side effects may repeat after a crash.
- DB outage: stop processing/acknowledging money events. Restore connectivity and replay source evidence. No durable incoming inbox is supplied yet.
- Refund failure: explicit API rejection leaves FAILED; unknown response leaves PROCESSING. Reconcile Telegram evidence before action. Never mark COMPLETED from an operator guess. Recovery after confirmed refund but local commit failure needs a reviewed implementation.

No scheduler, supervisor, alert integration, backup restore drill or load test was run. Maintenance frequency is configurable for a future single supervised worker. There must be no worker until deployment blockers are cleared.
