# 04 Final system architecture (implemented behavior only)

Labels: **IMPLEMENTED** (code exists and is tested), **MOCKED** (only tested against fakes), **PARTIAL**, **DISABLED**, **PLANNED** (documented, no code). Nothing here runs in production.

## Overview

Four Python 3 standard-library programs share one SQLite file (`AIH_DB`). There is no web framework, no ORM, no message queue and no external service dependency in code except the Telegram Bot API, an optional OpenAI-style LLM endpoint, and HTTP fetching of source pages.

```mermaid
flowchart LR
  R[research-engine aih CLI] -->|claims, tools, drafts| DB[(SQLite AIH_DB)]
  DB -->|VERIFIED unexpired claims only| B[telegram-bot aihbot long polling]
  DB --> P[publishing aihpub worker-once]
  DB --> A[admin-dashboard aihadmin WSGI]
  B -->|Bot API| TG[(Telegram)]
  P -->|Bot API, DISABLED by default| TG
  R -->|HTTP fetch| WEB[(source pages)]
  R -.->|optional, cap default 0| LLM[(LLM endpoint)]
```

| Component | Responsibility | Status |
| --- | --- | --- |
| `research-engine/aih` | candidates, tools, sources, evidence, claims (PROPOSED, VERIFIED, UNKNOWN, DISPUTED, EXPIRED, SUPERSEDED), drafts, expiry sweep | IMPLEMENTED; LLM extraction PARTIAL (never run live) |
| `telegram-bot/aihbot` free bot | commands, menus, search, preferences, support text, privacy, analytics events | IMPLEMENTED (mocked Telegram; partial dev-bot manual run) |
| `telegram-bot/aihbot` billing | plans, invoices, pre-checkout validation, payment records, membership, entitlement, refunds, invite provisioning, outbox | MOCKED, not wired into `app.py` |
| `publishing/aihpub` | publication state machine, approvals, jobs, worker, corrections, history | MOCKED, DISABLED unless `AIH_PUB_ENABLED=true` |
| `admin-dashboard/aihadmin` | login, sessions, RBAC, user/membership/payment/refund views, editorial, publishing admin, analytics, exports, audit, health | IMPLEMENTED with synthetic data; never deployed |

## Flows

**Telegram update flow (IMPLEMENTED, free bot only).** `app.run` calls `getUpdates` (long polling, `AIH_POLL_TIMEOUT`), sets `offset = update_id + 1` **before** handling, dispatches to `handlers.py`. Commands and callbacks produce `Reply` objects sent via `sendMessage` / `editMessageText`. Callback data is parsed by a strict grammar (`callbacks.py`); anything else is rejected. Unhandled update kinds, including payments, are ignored. This offset-before-handling behavior is why no payment receipt could be recovered (L-01).

**Research workflow (IMPLEMENTED, manual).** `candidate-add` -> `tool-add` / `session-start` -> `collect` (URL safety check, shared-host rule) -> `extract-manual` or `extract-ai` -> claims in PROPOSED -> `mark-review` -> `verify` (needs a human reviewer name and `--i-opened-the-source`) -> eligibility. Expiry via `expire-sweep`.

**Editorial approval and publishing (MOCKED).** Publication states: DRAFT_UNPUBLISHED -> EDITORIAL_REVIEW -> APPROVED -> SCHEDULED/QUEUED -> PUBLISHING -> PUBLISHED, with PUBLISH_FAILED, CANCELLED, ARCHIVED (`states.py` transition table). Eligibility needs verified claims; edits invalidate approval; premium content may only target the premium channel. A worker (`worker-once`) takes due jobs. A SENDING target interrupted without a message id becomes UNCERTAIN and is never resent automatically (P8-F03).

**Billing flow (MOCKED).** Invoice (XTR only) -> pre-checkout validation -> payment record (unique payload and charge id) -> transactional membership and entitlement activation -> outbox job for invite link -> expiry/renewal/cancellation/refund states. Entitlement is time-checked on every read. None of this is reachable from the running bot.

**Authentication and authorization.** Bot: Telegram user ids. The bot has no admin commands; admin operations exist only as service methods (`aihbot/admin.py`, `aihpub/service.py`) that check the actor id against `AIH_ADMIN_USER_IDS` and are audited when refused. Publishing fails closed when the allowlist is empty. Dashboard: owner created by CLI (`create-owner`), password login with lockout, server-side sessions, per-session CSRF token, SameSite=Strict cookies, roles OWNER/ADMIN/EDITOR/VIEWER (35 permissions defined, RBAC checked in `AdminBackend`). Telegram login in the dashboard is off by default and the function is not routed (P8-F10).

**Admin operations and analytics.** Routes `/ /users /memberships /payments /refunds /content /editorial /publishing /channels /research /analytics /health /audit /settings /login /logout`. Analytics read the shared tables; `data_origin` labels data PRODUCTION, OFFLINE_TEST, SYNTHETIC or UNSET so synthetic numbers are not shown as production.

**Background jobs.** Bot maintenance loop interval (`AIH_MAINTENANCE_INTERVAL_SECONDS`), publishing `worker-once`, research `expire-sweep`, billing `run_expiration`. **No scheduler or service definition exists in the repo**; each must be started by an operator (PLANNED).

**External integrations.** See [12](12-integrations-reference.md).

**Failure and recovery boundaries.** SQLite file is the single point of state; journal mode `delete`, busy_timeout 5000 ms (admin) (P8-F18). Telegram `sendMessage` is at-most-once on timeout/5xx (retry only on 429). Ambiguous refund or provisioning calls stay PROCESSING. Poison outbox jobs are retried or failed individually (P8-F04). There is no backup, restore or replication in code.

Database relationships: [09](09-entity-relationship-diagram.md). Tables: [08](08-database-schema-reference.md).
