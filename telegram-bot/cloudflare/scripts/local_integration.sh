#!/usr/bin/env bash
# Local runtime integration test: workerd (pywrangler dev) + LOCAL D1 + a local Telegram mock. Touches no Cloudflare account and no real Telegram bot.
# Needs: uv, and .dev.vars with TELEGRAM_API_BASE=http://127.0.0.1:8991 and TELEGRAM_WEBHOOK_SECRET=local-test-secret.
set -u
cd "$(dirname "$0")/.."
[ -f .dev.vars ] || { echo "create .dev.vars from .dev.vars.example first"; exit 2; }
rm -rf .wrangler /tmp/mock_tg.log
uv run pywrangler d1 migrations apply aih-bot --local >/tmp/migrate.log 2>&1 || { cat /tmp/migrate.log; exit 1; }
python3 integration/mock_telegram.py /tmp/mock_tg.log >/tmp/mock.out 2>&1 &
MOCK=$!
uv run pywrangler dev --port 8787 --ip 127.0.0.1 --test-scheduled >/tmp/dev.log 2>&1 &
DEV=$!
trap 'kill $MOCK $DEV 2>/dev/null; pkill -f workerd 2>/dev/null' EXIT
for i in $(seq 1 90); do curl -fs http://127.0.0.1:8787/health >/dev/null 2>&1 && break; sleep 1; done
python3 integration/run_local.py /tmp/mock_tg.log
RC=$?
echo "--- dev log (errors only) ---"; grep -iE "error|exception|traceback" /tmp/dev.log | head -10
exit $RC
