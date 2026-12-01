# Free tier limits (read from Cloudflare docs on 2026-12-01)

Sources: https://developers.cloudflare.com/workers/platform/limits/ , https://developers.cloudflare.com/d1/platform/limits/ , https://developers.cloudflare.com/d1/platform/pricing/ , https://developers.cloudflare.com/workers/languages/python/ , https://developers.cloudflare.com/changelog/post/2025-04-22-python-worker-cron-triggers/

| Limit | Free | This build |
|---|---|---|
| Worker requests/day | 100,000 | webhook plus 288 cron runs/day |
| CPU per invocation | 10 ms | NOT VERIFIED (see below) |
| Subrequests per invocation | 50 | at most ~3 per webhook; cron <= 8 jobs x 2 |
| Worker size | 64 MiB uncompressed | 160 KiB |
| Cron triggers | 5 | 1 |
| D1 rows read/day | 5,000,000 | tiny (see counters) |
| D1 rows written/day | 100,000 | ~10-15 per paid user flow |
| D1 queries per invocation | 50 | webhook 3 to 11, cron about 10 |
| D1 size | 500 MB per DB | audit grows slowly |
| Time Travel | 7 days | |
Daily D1 limits reset at 00:00 UTC; past them, queries fail until reset, and the worker then returns 5xx so Telegram retries.

## Measured locally (SQLite-backed double, real SQL; D1 row counters are not authoritative)
/membership 11 round trips (first call includes plan sync), pre_checkout 4, successful_payment 6, duplicate 4, /help 3, cron 11. Every one is far under 50. Local wall time through workerd with a local mock Telegram: 22 to 42 ms per webhook (includes the outbound call; not CPU).

## 10 ms CPU gate: NOT VERIFIED
CPU time of Python Workers cannot be measured credibly without deploying. Local workerd wall time is not CPU time, and Pyodide has startup cost (documented separately by Cloudflare, snapshotted). If real deployment measurement (Workers Metrics CPU p50/p99) exceeds 10 ms, status becomes BLOCKED - RESOURCE LIMIT and the fallback is the existing Oracle/other host plan in doc 05. Do not call this build production-ready until measured.
