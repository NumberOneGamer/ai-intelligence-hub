# 01 Final project overview

Audited commit at start of Phase 10: `e6156d5` (Phase 9). Audit date: 2026-12-01 (Cairo). All statements below were checked against the code and a fresh test run unless marked NOT VERIFIED.

## What AI Intelligence Hub is

A planned Telegram-first membership business: a public channel and bot for discovering AI tools and workflows, and a paid private channel ("AI Insider", priced in Telegram Stars). Content is meant to follow research, human claim verification, editorial approval, then publishing. Source of the business definition: [docs/01-business-foundation.md](../01-business-foundation.md) and ADR 0001.

## What actually works today (code runs and tests pass, nothing live)

- Research engine (`research-engine/`): SQLite store, source collection with URL safety checks, claim and evidence lifecycle, manual and optional LLM extraction (LLM spend cap defaults to 0), draft generation, CLI. 13 tools researched, 49 claims, **0 VERIFIED** (Phase 3 report; the database is not in the repo, so counts are NOT RE-VERIFIED in Phase 10).
- Telegram bot (`telegram-bot/`): long-polling bot with 12 commands, tested against a mocked Telegram only. Run by the owner against a development bot in Phase 4 (manual checklist partial; see Phase 4 report). With an empty verified library it shows no tools.
- Billing services (`telegram-bot/aihbot/billing*.py`, `payments.py`, `refunds.py`, `provisioning.py`, `outbox.py`): offline, mock-tested. **Not wired into the running bot.** `AIH_PREMIUM_*` settings make the bot refuse to start.
- Publishing (`publishing/`): state machine, approval, scheduling, worker, corrections. Mock-tested. Off unless `AIH_PUB_ENABLED=true`.
- Admin dashboard (`admin-dashboard/`): WSGI app with RBAC, audit, analytics, exports. Synthetic-data tests only. Never deployed.

## What is partial, mocked, disabled or missing

See [12](12-integrations-reference.md), [18](18-production-readiness-assessment.md) and [19](19-known-issues-and-technical-debt.md). In short: no payment can be received (L-01), no claim is verified, no content is published, nothing is deployed, no live LLM run happened, backups and restore are undocumented as running or tested.

## How to run and test

[06 developer setup](06-developer-setup-guide.md) and [13 testing baseline](13-testing-and-quality-baseline.md). Four `unittest` suites plus `security-tests/`: 466 tests, all passing, 13 skipped (research engine real-data tests).

## Where to read next

| Need | Document |
| --- | --- |
| Final status of each phase | [02](02-phase-1-9-status-audit.md) |
| Contradictions found | [03](03-cross-phase-consistency-audit.md) |
| Architecture | [04](04-final-system-architecture.md) |
| What blocks launch | [18](18-production-readiness-assessment.md), [17](17-owner-decision-register.md) |
| Owner handover | [16](16-business-and-owner-handover.md) |
| Final report | [PHASE-10-REPORT.md](PHASE-10-REPORT.md) |

A Phase 10 completion is a documentation and audit result. It does not mean the platform is commercially ready or launched.
