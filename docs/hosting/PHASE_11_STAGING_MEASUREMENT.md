# Phase 11 staging CPU measurement (2026-12-01)

Status: MEASURED on a real deployed staging Worker. Verdict: fails the 10 ms free-plan CPU gate as defined in the Phase 11 final report. Awaiting owner decision A/B/C below.

## What was deployed (staging only, nothing on production)
- D1 database `aih-bot-staging` (id ed3bec4a-a9af-4ada-9c16-c556539eeb28), migration 0001 applied (31 commands, OK).
- Worker `aih-telegram-bot-staging` at https://aih-telegram-bot-staging.siefmahmoud020202.workers.dev with the `*/5` cron trigger.
- Secrets: dev bot token (not the production bot), random webhook secret. Billing vars copied into `[env.staging.vars]` because wrangler named environments do not inherit top-level `[vars]`.
- Live contract checks: 403 on wrong secret, 200 with dedupe on repeat delivery, 500 (Telegram retries) on Telegram failure.

## CPU numbers (Cloudflare GraphQL `workersInvocationsAdaptive`, script aih-telegram-bot-staging)
- 250 synthetic webhook invocations, mixed paths (/help with failing Telegram call, ignored update types, duplicates, pre-checkout), 0 errors, 0 `exceededCpu` outcomes.
- 00:50 UTC window (167 req): CPU p50 9.86 ms, p99 34.8 ms.
- 00:55 UTC window (83 req): CPU p50 9.29 ms, p99 44.1 ms.
- First cold sample (30 req): p50 13.1 ms, p99 58.1 ms.
- Cron invocation CPU: NOT VERIFIED separately (the data set does not split by trigger type).

## Limits (https://developers.cloudflare.com/workers/platform/limits/)
Free plan: 10 ms CPU per HTTP request and per cron run; network and D1 wait does not count. Isolates have built-in flexibility for infrequent overage; consistent overage is terminated with Error 1102 (outcome `exceededCpu`). Worker startup has a separate 1 s limit.

## Interpretation
- p50 sits at 9.3-9.9 ms with no headroom; p99 is 3.5-5.8x over the line. The port of the content bot will add CPU, not remove it.
- Empirically, 250/250 invocations including 44-58 ms ones completed without termination, and the webhook design (5xx + Telegram retry + dedupe) makes an occasional 1102 recoverable.
- By the gate in PHASE_11_FINAL_REPORT.md (p50/p99 over 10 ms means BLOCKED - RESOURCE LIMIT), this build is BLOCKED on the free plan unless the owner accepts the risk.

## Owner options
A) Proceed on the free plan, accept termination risk, monitor `exceededCpu` in Workers metrics.
B) Workers Paid plan: CPU limit becomes minutes, gate passes by construction (costs money).
C) Keep the fallback host plan in doc 05 for the bot; keep Cloudflare for other projects.

## Content-bot port on staging (Dec 1, 2026, ~03:17 Cairo)

Content bot (screens, search, callbacks, users, nav, analytics) ported to async D1 in `telegram-bot/cloudflare/src/aihbot_worker`; migration 0002 applied to staging D1.
Synthetic webhook traffic (/start, plain-text search, /help, callback `m:cats`; empty library; fake user ids, Telegram sends to them fail harmlessly):

- fetch CPU per request (Cloudflare GraphQL, 17 samples-windows): about 11 ms best, typically 35-40 ms, worst 66 ms.
- 0 errors, 0 exceededCpu, status `success` on every invocation, including values far above 10 ms.
- Cron runs (no content work) measured 31-37 ms CPU, also `success`.
- NOT VERIFIED: why no exceededCpu is reported at 35-66 ms on the free plan. Docs say 10 ms CPU per request; consistent overage gives Error 1102. Enforcement may be lenient/averaged or not shown in this metric. Do not rely on it for launch.
- Two of 14 synthetic requests returned our own 5xx (retry path); cause NOT VERIFIED (possible transient Telegram/D1 error). Telegram retries those.
