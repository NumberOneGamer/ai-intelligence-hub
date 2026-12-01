# Phase 11 baseline audit (Gate A)

Audited at commit `2490879`, 2026-12-01. Nothing was deployed or created on Cloudflare.

## What the bot is today
- `telegram-bot/aihbot` is pure standard library Python. Entry: `app.py` runs `getUpdates` long polling. `Dispatcher.handle_update` (`handlers.py`) handles `message` and `callback_query` only.
- `telegram.py` is a urllib client. `config.require_token()` refuses to start when premium config is set (billing is not wired into the running bot yet).
- Billing (Phase 5: `payments`, `membership`, `refunds`, `provisioning`, `outbox`, `admin`, `plans`, `audit`) is offline code with tests. It uses synchronous `sqlite3` and `BEGIN IMMEDIATE` through `dbtx.tx`.
- Content screens read the research-engine tables (`tool`, `claim`, ...) through `aih.db`, `aih.enums` and a taxonomy doc read from disk.

## SQLite features the schema uses
Partial unique indexes, triggers (payment immutable, no-delete, status guard, charge-once; audit append-only), `INSERT OR IGNORE`, `ON CONFLICT DO UPDATE`, `GLOB` and `CHECK` constraints, UNION with LIMIT (reconcile). All of these were proven to work in local D1 (see the compatibility matrix).

## Baseline tests before any change
telegram-bot 159, research-engine 84 (13 skipped), publishing 81, admin-dashboard 126, security-tests 16. All passing at `2490879`.

## Findings that shaped the design
1. Polling must become a webhook. ADR 0012 already anticipated a receiver feeding `Dispatcher.handle_update`.
2. D1 has no interactive transactions. Every `BEGIN IMMEDIATE` block must become a single `batch()` (atomic) with guards in the SQL.
3. A Python Worker bundles only modules under the entry file's directory. Code in sibling folders is not importable. So the worker is self-contained in `telegram-bot/cloudflare/src/aihbot_worker`.
4. `docs/11-owner-policies/05-free-hosting-research.md` recommended Oracle and said Cloudflare needs a webhook rewrite. That is still true; Phase 11 does the rewrite. The hosting choice remains the owner's; this phase does not change doc 05's recommendation text beyond a pointer.
5. Owner values on record: 250 Stars per 30 days, support contact @M4vx_1. Not supplied: owner Telegram id, admin ids, premium channel id. Refund policy is a draft.
