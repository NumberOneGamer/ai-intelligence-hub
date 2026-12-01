# Environment and secrets

| Name | Kind | Where | Notes |
|---|---|---|---|
| `TELEGRAM_BOT_TOKEN` | secret | `wrangler secret put` / `.dev.vars` | never in repo, logs or docs |
| `TELEGRAM_WEBHOOK_SECRET` | secret | same | checked on every webhook call |
| `DB` | D1 binding | `wrangler.toml` | no password, no public endpoint |
| `PREMIUM_PLAN_ID`, `PREMIUM_STARS_PRICE`, `PREMIUM_DURATION_DAYS` | var | `wrangler.toml` | no code default: billing disabled until set (currently 250 / 30, owner-confirmed) |
| `PREMIUM_PLAN_NAME`, `PREMIUM_PLAN_DESCRIPTION`, `INVOICE_TTL_MINUTES` | var | `wrangler.toml` | |
| `SUPPORT_CONTACT` | var | `wrangler.toml` | @M4vx_1 (owner-stated) |
| `PREMIUM_CHANNEL_ID` | var | `wrangler.toml` | empty = no channel provisioning |
| `REFUNDS_ENABLED` | var | `wrangler.toml` | refunds are not ported; flag is ignored |
| `TELEGRAM_API_BASE` | var | `.dev.vars` only | local mock server override; do not set in production |

Local: copy `.dev.vars.example` to `.dev.vars` (gitignored along with `.wrangler/`, `python_modules/`, `.venv-workers/`). Use a fake token locally.
Logs: the worker prints counters only. `config.redact` masks token-shaped strings; `TelegramError` never carries the request URL; audit metadata drops keys containing token, secret, password, link, payload, authorization.
Not introduced: any public DB endpoint, any admin HTTP route. Administrative operations are not ported (the existing admin model stays offline).
