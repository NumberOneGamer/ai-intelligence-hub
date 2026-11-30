# 18 Configuration and deployment

Environment only; placeholders in `admin-dashboard/dashboard.env.example`. Validated at startup (`check-config`).

| Variable | Default | Meaning |
| --- | --- | --- |
| AIH_DB | aih.db | SQLite file shared with the bot |
| AIH_ADMIN_USER_IDS | empty | Telegram ids allowed to change backend state |
| AIHADM_HOST / PORT | 127.0.0.1 / 8787 | Bind address. Non-loopback is refused unless AIHADM_ALLOW_PUBLIC_BIND=true |
| AIHADM_SECURE_COOKIES | true | Secure flag; public bind requires it |
| AIHADM_SESSION_TTL_SECONDS | 28800 | Absolute session life |
| AIHADM_IDLE_TIMEOUT_SECONDS | 1800 | Idle expiry |
| AIHADM_MAX_LOGIN_FAILURES / LOGIN_WINDOW_SECONDS | 5 / 900 | Rate limit |
| AIHADM_EXPORT_MAX_ROWS | 5000 | Export cap |
| AIHADM_PAGE_SIZE | 25 | List page size |
| AIHADM_TELEGRAM_LOGIN | false | Optional widget; needs AIH_BOT_TOKEN in the environment |
| AIHADM_LOG_LEVEL | INFO | Logging |

Not configurable in Phase 7: aggregation schedule (metrics are computed per request), retention, external alert channels. These are documented gaps, not hidden settings.

Startup: `python -m aihadmin init-db`, `create-owner`, `check-config`, `serve`. Plain HTTP on loopback; for any remote access put it behind HTTPS and an access-controlled reverse proxy (not provided, NOT VERIFIED). Stop with Ctrl-C or SIGTERM; requests are short and SQLite commits per statement. Backup: copy the SQLite file with `sqlite3 aih.db ".backup file"` while running. Restore: stop, replace the file, `init-db`. Recovery of a lost owner: stop the dashboard and use `create-owner` on a copy only if no accounts exist; otherwise an owner must be reset through the database by the operator (manual, undocumented risk).

Smoke run (empty database, loopback): `check-config` ok, `init-db` ok, `create-owner` printed a one-time password, a second `create-owner` refused, `GET /` returned 303 to /login with security headers, `GET /login` 200, `AIHADM_HOST=0.0.0.0` refused.
