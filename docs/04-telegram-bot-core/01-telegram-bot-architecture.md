# 01 - Telegram Bot Architecture

Status: Phase 4 | Depends on: [Phase 2 doc 01](../02-content-infrastructure/01-content-architecture.md), [Phase 3 doc 02](../03-ai-research-engine/02-research-engine-architecture.md) | Code: `telegram-bot/aihbot/`

## 1. Principles

1. The research engine and its approved records are the only source of content. The bot keeps no copy of tool facts.
2. No business logic in Telegram handlers. Handlers parse, rate limit, route and report errors.
3. Everything the bot can show passes one gate in `content.py`. Access rules are enforced in the service, not by hiding buttons.
4. Python 3 standard library only, same as Phase 3. Nothing to install.

## 2. Layers (brief section 4)

| # | Layer | Module | Responsibility |
| --- | --- | --- | --- |
| 1 | Telegram transport | `telegram.py` | Bot API calls over HTTPS, bounded retries, token redaction |
| 2 | Command handlers | `handlers.py` (`Dispatcher._route_text`) | Command table, maps a command to a screen |
| 3 | Callback handlers | `handlers.py` + `callbacks.py` | Strict callback grammar, forged or stale data rejected |
| 4 | Conversation and navigation state | `nav.py` | Back target and last search per user, in memory, expiring, bounded |
| 5 | User profile service | `users.py` | Minimal profile and preferences |
| 6 | Content query service | `content.py` | Eligibility rules, tool, workflow, resource and preview queries, access enforcement |
| 7 | Research Engine integration | `_engine.py`, `store.py`, `content.py` | Imports package `aih`, opens the same SQLite file, reads `tool` and `claim` |
| 8 | Search and filtering | `search.py` | Local scoring over eligible tools |
| 9 | Premium preview | `content.py` (`list_previews`, `get_workflow`) and `access.py` | Teaser text only, steps withheld |
| 10 | Support and policy | `policies.py` | Static text, configurable support contact |
| 11 | Logging and analytics | `logsetup.py`, `analytics.py` | JSON logs with redaction, whitelisted events |
| 12 | Persistence | `store.py`, `schema.sql` | Adds `bot_*` tables and three content tables to the Phase 3 file |

`screens.py` is the controller between layers 2 to 3 and the services. It builds every user-visible reply. `app.py` wires everything and runs the long polling loop.

## 3. Request flow

```
Telegram -> getUpdates -> Dispatcher.handle_update
   -> validate shape (private chat, int user id, text only, length)
   -> rate limit -> UserService.touch
   -> Screens.<screen>(user_id, ...) -> ContentService / SearchService / UserService / Analytics
   -> Reply(text, inline keyboard) -> sendMessage or editMessageText
```

Reusable services: `ContentService`, `SearchService`, `UserService`, `Analytics`, `AccessPolicy` take a database connection and return plain data. A later admin interface can import them without Telegram.

## 4. Data flow and authority

| Data | Owner | Bot access |
| --- | --- | --- |
| tool, source, evidence, claim, verification_event | Phase 3 research engine | read only (tool, claim) |
| workflow, workflow_step, workflow_tool, resource, premium_preview | Content, filled by a future editorial process | read only |
| bot_user, bot_pref_category, bot_pref, bot_event, bot_meta | Bot | read and write |

A test (`test_bot_does_not_write_content_tables`) fails if bot code contains an INSERT, UPDATE or DELETE on a content table.

## 5. Temporary assumptions

- TA-2: Python standard library and SQLite, because ADR 0004 (PostgreSQL) and ADR 0006 (Python and SQLite) are both Proposed. Nothing here makes either permanent. See [ADR 0009](../decisions/0009-telegram-bot-stack-and-content-eligibility.md).
- TA-3: the three content tables (workflow, resource, premium_preview) are defined in `telegram-bot/aihbot/schema.sql` because the Phase 3 database has no workflow model yet. They mirror Phase 2 doc 03 for the fields the bot shows. They start empty.
- TA-4: long polling (`getUpdates`), not webhooks. No public URL or TLS is needed for the first version.

## 6. What is not in this phase

Payments, subscriptions, entitlements, publishing to channels, admin dashboard, autonomous research. A test scans the bot source for payment and publishing API names.
