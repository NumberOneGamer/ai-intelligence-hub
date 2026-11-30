# 11 - Testing and Validation

Status: Phase 4 | Code: `telegram-bot/tests/` | Run: `cd telegram-bot && python3 -m unittest discover -s tests`

## 1. Principles

- Telegram is always mocked in automated tests (`FakeClient`, scripted HTTP opener). No test contacts Telegram or sends a real message.
- Test data is the clearly fake fixture in `aihbot/devfixture.py` (names start with "Fixture"). It is built through the real research engine API, including human-reviewer verification of claims, so the engine rules are exercised. It never touches the real research database.
- The real Phase 3 research records (13 tools, 49 claims) are loaded from the committed JSON exports into a temporary database and checked against the publication rules.

## 2. Results (run on 2026-11-30, Python 3.10.12)

| Suite | Tests | Result |
| --- | --- | --- |
| telegram-bot (Phase 4) | 88 | all OK |
| research-engine (Phase 3, unchanged) | 84 run, 13 skipped (they need the local page archive, which is not committed; same as Phase 3) | OK |

## 3. Coverage by test class

| Brief section 20 item | Test class (file) |
| --- | --- |
| command routing | Commands (test_handlers) |
| callback routing, forged callbacks | CallbackGrammar (test_callbacks_ui), Navigation |
| search normalisation, relevance, partial match, hostile input | Search (test_content_access) |
| category filtering, pricing filters, pagination | Eligibility |
| content eligibility | Eligibility, RealRecords |
| access control, unauthorized premium access | PremiumAccessEnforcedServerSide, Navigation |
| preference management, user persistence, invalid user ids | Users (test_users_privacy) |
| empty states | EmptyLibrary, RealRecords |
| message formatting and size | MessageFit, EveryScreenIsWithinTelegramLimits |
| handler to content service | Navigation, Commands |
| content service to research DB | Eligibility, RealRecords |
| tool detail, workflow, premium preview retrieval | Eligibility, Navigation |
| error handling | Resilience, Client (test_telegram_app) |
| SQL injection | Search.test_empty_short_and_hostile_input (tables intact afterwards) |
| oversized messages | Commands.test_oversized_input |
| missing credentials, secret redaction | ConfigAndSecrets |
| runner, offsets, shutdown, bounded failure | Runner |
| Phase 1 to 3 intact, no payment or publishing code | Integrity (test_phase_integrity) |

## 4. What the tests do not prove

- They do not prove that the real Telegram service accepts these requests. Real integration is NOT VERIFIED (section 5).
- Tool, search and workflow behaviour is proven on fixture data. No real tool is publishable yet.
- The engine's SQL was never run on PostgreSQL. This phase does not use PostgreSQL.

## 5. Manual integration test with a development bot (partially performed)

A partial authorized development-bot test was performed on 2026-12-01 (EET). See PHASE-4-REPORT.md section 12 for the observed results and items still NOT VERIFIED. To repeat or complete it:

1. Create a development bot with BotFather (separate from production).
2. `export AIH_BOT_TOKEN=...` and `export AIH_ENV=development` in your shell. Do not write the token in a file that is committed.
3. Build a throwaway fixture database: `AIH_ENV=development python3 -m aihbot.devfixture /tmp/aih-dev.db` and `export AIH_DB=/tmp/aih-dev.db`.
4. `python3 -m aihbot check`, then `python3 -m aihbot run`.
5. In a private chat with the dev bot, walk the checklist: /start, each command, Home, Discover, Categories, a tool page, Back, search, a premium workflow, Account preferences, Delete my data, a stale button (tap an old message after restart).
6. Record results in the report section 12 with date, bot username, and any failure.

Never use the fixture database with the production bot.
