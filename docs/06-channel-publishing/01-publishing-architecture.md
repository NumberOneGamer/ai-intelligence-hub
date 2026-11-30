# 01 Publishing architecture

Phase 6 adds a `publishing/` package (`aihpub`) beside `research-engine/` and `telegram-bot/`. It reuses the real
seams: the Phase 3 SQLite store and research tables (read-only), the Phase 4 `TelegramClient` transport and admin
identity mechanism, and the Phase 5 billing tables (read-only boundary checks). Python 3 standard library only.

```
research records (Phase 3, read-only)      content tables (Phase 4, read-only)
        |                                            |
        v                                            v
+------------------+   human admin    +---------------------------+
| eligibility.py   +----------------> | service.py (pipeline)     |
| (evidence gate)  |                  | draft->review->approve->  |
+------------------+                  | schedule/queue            |
                                      +------------+--------------+
                                                   | pub_job (dedupe key)
                                                   v
                                      +---------------------------+      plain text
                                      | worker.py (claim, retry,  +----->+ publisher.py
                                      | recovery, idempotency)    |      | outcome classify
                                      +------------+--------------+      +------+-------+
                                                   | pub_target (one per channel)       |
                                                   v                                   v
                                      pub_publication / pub_approval /        TelegramClient
                                      pub_history (append-only)               (Phase 4 transport)
```

Layers: eligibility (evidence gate) -> editorial pipeline (state machine + approval) -> scheduler/queue (pub_job)
-> worker (idempotent execution) -> publisher (Telegram outcome classification) -> admin/corrections (operations).
Every write goes through `aihpub.store.write`, which refuses any non-`pub_*` table: Phase 6 cannot modify research
records, payment history, memberships or entitlements by construction.

Config (`config.py`) is env-only. Production publishing is disabled unless `AIH_PUB_ENABLED=true`; CLI `worker-once`
refuses otherwise. The dashboard and analytics are Phase 7 and do not exist.
