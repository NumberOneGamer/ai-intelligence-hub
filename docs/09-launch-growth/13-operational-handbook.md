# 13 Operational handbook

Status: **draft procedures, none exercised on a live host.** Commands come from repo READMEs. Secrets stay in the environment or the owner's vault, never in git, docs, logs or chat. The private channel id and invite links stay out of the repo.

## Start and stop
- Check config and database (no network): `cd telegram-bot && python3 -m aihbot check`
- Run bot (long polling): `AIH_BOT_TOKEN=... python3 -m aihbot run` (use a development bot first)
- Stop publishing instantly: unset `AIH_PUB_ENABLED` and restart the worker.
- Stop sales: unset the premium config (the bot refuses to start with it half set).
- Process supervisor, restart on crash: NOT BUILT (no systemd unit or similar is in the repo).

## Environment configuration
Reference files: `telegram-bot/premium.env.example`, `publishing/publishing.env.example`, `admin-dashboard/dashboard.env.example`. Required for the free bot: `AIH_BOT_TOKEN`, `AIH_DB`, `AIH_SUPPORT_CONTACT`, `AIH_ADMIN_USER_IDS`. Do not set Premium or publishing values until the matching blockers close.

## Database backup, verification and restore (not built)
The database is a single SQLite file. Proposed procedure (NOT TESTED):
1. Stop writers or use SQLite online backup (`sqlite3 db ".backup file"`).
2. Copy the backup off the host, encrypted if it holds user ids or billing records.
3. Verify: open the copy, run `PRAGMA integrity_check;` and `PRAGMA foreign_key_check;`, compare table counts.
4. Restore: stop services, replace the file, run `python3 -m aihbot check`, restart, confirm one `/start`.
5. Rehearse the restore on a copy before launch and record the time it took. Daily backup, keep 7 days (estimate, owner to confirm).

## Scheduled jobs
Expiration, outbox and publishing workers exist as code but nothing schedules them (L-03). Needed before launch: expiration run every 60 seconds or hourly, with an alert when it has not run for 2 hours.

## Research operations
Follow `docs/03-ai-research-engine/06-research-operations-guide.md`. Never mark a claim VERIFIED automatically. Keep the LLM cap at 0.

## Content review and publishing
Owner approves each post (doc 17 of Phase 6). Run the weekly cycle from doc 05. Corrections follow doc 05 rule 4.

## Billing monitoring and reconciliation (future)
Daily: compare Telegram Star transactions with billing records and memberships; any mismatch becomes a ticket. Refund escalation: owner only, logged.

## Incident response and recovery
Use `docs/08-security-quality-assurance/19-incident-response-runbook.md`: wrong post, leaked bot token (revoke in BotFather, rotate, search logs), dashboard takeover, payments, LLM spend. Service recovery order: database, bot, workers, publishing, dashboard.
