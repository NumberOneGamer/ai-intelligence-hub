# 12 - Deployment and Operations

Status: Phase 4 | Not deployed. Nothing in this repository has contacted Telegram.

## 1. Requirements

Python 3.10 (tested; older 3.x versions are untested), standard library only, no install step. Outbound HTTPS to api.telegram.org. A writable SQLite file.

## 2. Environment variables

| Variable | Required | Meaning |
| --- | --- | --- |
| AIH_BOT_TOKEN | to run | Bot token from BotFather. Never commit it, never put it on a command line that is logged |
| AIH_DB | no | SQLite file. Default `research-engine/research-data/research.db` |
| AIH_SUPPORT_CONTACT | no | Shown by /support. Empty means "not configured yet" |
| AIH_ENV | no | `production` (default) or `development` |
| AIH_LOG_LEVEL | no | DEBUG, INFO (default), WARNING, ERROR |
| AIH_POLL_TIMEOUT | no | Long polling seconds, 1 to 50, default 30 |
| AIH_DEV_PREMIUM_USER_IDS | development only | Comma separated Telegram ids for the premium test fixture. Refused in production |

## 3. Commands

```sh
cd telegram-bot
python3 -m aihbot check     # validates config and database, no network, prints publishable tool count
python3 -m aihbot run       # starts long polling
```

Exit codes: 0 clean stop, 1 too many consecutive Telegram failures (let a supervisor restart), 2 configuration error.

## 4. Running as a service (example, not tested)

A systemd unit with `Restart=on-failure`, `EnvironmentFile=/etc/aih/bot.env` (mode 600, outside the repository), `WorkingDirectory=<repo>/telegram-bot`, `ExecStart=/usr/bin/python3 -m aihbot run`.

## 5. Operations

- One process only. SQLite and the in-memory rate limiter and navigation state assume a single instance. Do not run two pollers with the same token (Telegram rejects the second with a conflict error).
- Back up the SQLite file. It holds research records and bot users.
- Rotate the token in BotFather if it is ever exposed, then restart.
- Webhooks are not implemented (TA-4). Switching later means calling setWebhook, and getUpdates stops working while a webhook is set (Bot API: the two methods are mutually exclusive).
- Logs are JSON lines on stderr. They contain no tokens, message text or user ids.

## 6. Before the first real launch (owner decisions)

Accept or replace ADR 0004, 0006, 0009 to 0012; set a support contact; publish terms and a privacy policy; decide how tools get approved (no approve command exists); create content. Until content is approved the bot shows empty states.
