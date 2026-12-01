# Deployment guide (for the owner, after a separate go)

Phase 11 did NOT deploy and created NO Cloudflare resource. Everything below is untested against a real account. Commands are PowerShell friendly; run them in `telegram-bot\cloudflare`.

## 0. Decisions needed first
- Which Cloudflare API token to use (a least-privilege token scoped to Workers and D1 for this account is the safe choice).
- Premium channel id, owner Telegram id and admin ids if wanted.
- Explicit go to deploy and a separate go to change the Telegram webhook.

## 1. Local check (no account needed)
```
uv sync
copy .dev.vars.example .dev.vars        # edit values; file is gitignored
python -m unittest discover -s tests
bash scripts/local_integration.sh       # needs bash (WSL or Git Bash)
```
## 2. Create the D1 database (creates a Cloudflare resource)
```
uv run pywrangler d1 create aih-bot
```
Put the returned id in `wrangler.toml` (`database_id`). Repeat with `aih-bot-staging` for staging.
## 3. Migrate
```
uv run pywrangler d1 migrations apply aih-bot --remote
```
## 4. Secrets (never in files)
```
uv run pywrangler secret put TELEGRAM_BOT_TOKEN
uv run pywrangler secret put TELEGRAM_WEBHOOK_SECRET
```
The webhook secret: 16-256 chars of `A-Z a-z 0-9 _ -`.
## 5. Deploy
```
uv run pywrangler deploy
```
Check `https://<worker>.workers.dev/health` returns `{"ok":true,"configured":true,"billing_ready":true}`.
## 6. Stop the old poller, then set the webhook
Polling and a webhook cannot both be active for one bot. Stop `aihbot.app`, then:
```
python scripts/webhook_ops.py info            # dry run by default
python scripts/webhook_ops.py set https://<worker>.workers.dev/webhook --execute
python scripts/webhook_ops.py info --execute
```
Pending updates are kept by default. Use staging with a test bot first.
## 7. Verify live
Send `/membership` from a test account, pay a small Stars test if available, confirm `job_run` rows and the outbox drain (see OPERATIONS_RUNBOOK.md). Until then the status is DEPLOYMENT READY at best, never LIVE VERIFIED.
