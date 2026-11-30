# 07 Environment and configuration reference

Compiled by scanning every `os.environ` / `env.get` use in the code at `e6156d5` (49 variables). "Req" = required to run that component. Sensitive means it must never enter git, chat or logs. Ranges are the clamps in the code. Missing required configuration fails safely: VERIFIED for bot token, admin ids, non-loopback bind and half-set premium config (error messages observed on 2026-12-01).

| Variable | Purpose | Req | Default | Example | Sensitive | Consumers |
| --- | --- | --- | --- | --- | --- | --- |
| `AIH_DB` | SQLite file | no | **differs**: research CLI `research.db` (cwd); bot `research-engine/research-data/research.db`; admin `aih.db`; publishing CLI: unset means an in-memory database that vanishes on exit (`cli.py` line 36), so every `aihpub` command is a no-op without `AIH_DB` | `/var/lib/aih/aih.db` | no | all |
| `AIH_ENV` | `development` or production | no | `production` | `development` | no | bot, devfixture |
| `AIH_BOT_TOKEN` | Bot API token | bot run, `aihpub health/worker-once`, dashboard Telegram login | none | placeholder only | **yes** | bot, publishing, admin |
| `AIH_ADMIN_USER_IDS` | comma separated numeric Telegram admin ids | publishing admin ops, dashboard init/create-owner | empty (publishing denies all) | `123456789` | no | bot, publishing, admin |
| `AIH_SUPPORT_CONTACT` | support contact shown to users | no (but unset today) | empty | `@handle` | no | bot (200 chars max) |
| `AIH_POLL_TIMEOUT` | long poll seconds | no | 30 | 30 | no | bot |
| `AIH_LOG_LEVEL` | log level | no | INFO | INFO | no | bot |
| `AIH_DEV_PREMIUM_USER_IDS` | dev-only fake Premium users | no | empty | `111` | no | bot; refused unless `AIH_ENV=development` |
| `AIH_PREMIUM_STARS_PRICE` | plan price in Stars | required to enable billing | none (0 = off) | owner-approved integer, 1 to 100000 | no | bot config (blocked, see below) |
| `AIH_PREMIUM_CHANNEL_ID` | private channel id | with billing | none | `-100...` (do not commit) | treat as private | bot, publishing fallback |
| `AIH_PREMIUM_PLAN_ID` / `_NAME` / `_DESCRIPTION` | plan labels | no | `ai-insider` / `AI Insider` / built-in text | | no | bot |
| `AIH_PREMIUM_DURATION_DAYS` | membership length | no | 30 (1 to 366) | 30 | no | bot |
| `AIH_INVOICE_TTL_MINUTES` | invoice life | no | 60 (5 to 1440) | | no | bot |
| `AIH_INVITE_TTL_MINUTES` | invite link life | no | 60 (5 to 10080) | | no | bot |
| `AIH_EXPIRY_WARNING_DAYS` | reminder window | no | 3 (1 to 30) | | no | bot, admin |
| `AIH_MAINTENANCE_INTERVAL_SECONDS` | maintenance loop | no | 60 (10 to 3600) | | no | bot |
| `AIH_REFUND_PROCESSING_ENABLED` | refund flag | no | false | false | no | bot. A flag alone cannot enable refunds; an approved policy implementation is also required |
| `AIH_PUB_ENABLED` | production publishing switch | no | false (only the exact word true enables) | false | no | publishing |
| `AIH_PUB_PUBLIC_CHANNEL_ID` | public channel | for public publishing | empty | `@ai_intelligence_hub` | no | publishing |
| `AIH_PUB_PREMIUM_CHANNEL_ID` | premium channel | for premium publishing | falls back to `AIH_PREMIUM_CHANNEL_ID` | `-100...` | treat as private | publishing |
| `AIH_PUB_TIMEZONE` | planning timezone | no | UTC | `Africa/Cairo` | no | publishing |
| `AIH_PUB_MAX_ATTEMPTS` | retries | no | 3 (1 to 10) | | no | publishing |
| `AIH_PUB_RETRY_BACKOFF_SECONDS` / `_MAX_BACKOFF_SECONDS` | backoff | no | 60 (5 to 3600) / 3600 (60 to 86400) | | no | publishing |
| `AIH_PUB_WORKER_POLL_SECONDS` | worker poll | no | 30 (5 to 3600) | | no | publishing |
| `AIH_PUB_STALE_JOB_SECONDS` | stale job threshold | no | 600 (60 to 86400) | | no | publishing |
| `AIHADM_HOST` / `_PORT` | bind | no | 127.0.0.1 / 8787 | | no | admin |
| `AIHADM_ALLOW_PUBLIC_BIND` | allow non-loopback | no | false | | no | admin |
| `AIHADM_SECURE_COOKIES` | Secure cookie flag | no | true | false for local http only | no | admin |
| `AIHADM_SESSION_TTL_SECONDS` | session life | no | 28800 (300 to 604800) | | no | admin |
| `AIHADM_IDLE_TIMEOUT_SECONDS` | idle timeout | no | 1800 (60 to 86400) | | no | admin |
| `AIHADM_MAX_LOGIN_FAILURES` / `_LOGIN_WINDOW_SECONDS` | lockout | no | 5 (3 to 20) / 900 (60 to 86400) | | no | admin |
| `AIHADM_EXPORT_MAX_ROWS` / `_PAGE_SIZE` | limits | no | 5000 / 25 | | no | admin |
| `AIHADM_TELEGRAM_LOGIN` | Telegram login | no | false (not routed, P8-F10) | | no | admin |
| `AIHADM_DISPLAY_TIMEZONE` | display tz | no | UTC | | no | admin |
| `AIHADM_LOG_LEVEL` | log level | no | INFO | | no | admin |
| `AIH_OPERATOR` | operator label in research logs | no | `operator` | | no | research CLI |
| `AIH_LLM_BASE_URL` | LLM endpoint (https only) | for `extract-ai` | none | | no | research |
| `AIH_LLM_API_KEY` | LLM key | for `extract-ai` | none | | **yes** | research |
| `AIH_LLM_MODEL` | model name | for `extract-ai` | none | | no | research |
| `AIH_LLM_MAX_USD` | spend cap, finite and > 0 | for `extract-ai` | none (no paid call without it) | | no | research |
| `AIH_LLM_PRICE_IN_PER_MTOK` / `_OUT_` | price per million tokens | no | NaN (unknown cost marks the cap used, P8-F06) | | no | research |

## Documentation versus code

- The example files `premium.env.example`, `publishing.env.example`, `dashboard.env.example` match the variables above. `AIHADM_ALLOW_PUBLIC_BIND`, `AIHADM_DISPLAY_TIMEZONE` and `AIH_PREMIUM_PLAN_DESCRIPTION` are in code but not in the example files. `AIH_PUB_STALE_JOB_SECONDS` and others are in publishing example. `AIH_PREMIUM_*` set together with a price blocks `aihbot run` by design (`config.py` line 153).
- Placeholder channel ids in the repo are test values, except the public channel id and handle, which are public. The private channel id and invite link are not in the tree or history (scan in [14](14-final-security-review.md)).
- No defaults were changed in Phase 10.
