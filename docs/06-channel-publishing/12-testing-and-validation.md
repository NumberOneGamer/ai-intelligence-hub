# 12 Testing and validation

All Phase 6 tests are automated and reproducible with mocks only. No real Telegram channel, bot token, content,
payment or membership was used. Mocks are not live evidence: real channel publishing is NOT VERIFIED.

Command:
```
cd publishing && python3 -m unittest discover -s tests
```
Result at delivery: **81 run, OK, 0 failures, 0 errors, 0 skipped.**

Per-suite coverage (brief section 15):
- Editorial (11 tests): draft cannot publish; unverified/disputed/missing/expired evidence blocks; missing human
  approval blocks; changed content invalidates approval; approved content queues; invalid transitions rejected.
- Audience (10): PUBLIC->public only; PREMIUM->Premium only; missing/invalid audience blocks; tampering caught;
  Premium never public; missing Premium channel blocks only Premium.
- Publishing (11): success + message id persistence; recoverable failure + retry; rate limit to exhaustion;
  permanent failure no-retry; duplicate job and duplicate processing prevention; ambiguous outcome preserved;
  partial multi-channel accuracy; cancellation; final pre-send check.
- Scheduling (11): future schedule waits; due runs; past rejected; reschedule; cancel; UTC handling; timezone config;
  missed-job recovery; idempotent repeat runs; crash recovery; fresh RUNNING untouched.
- Security (12): unauthorized publishing/approval; Premium id exposure; malformed/oversized bodies; secret leakage;
  internal metadata; history scrubbing; invalid channel config; tampered body/audience; revoked approval;
  concurrency; append-only history.
- Corrections (5), Admin (7), Integration (14): Phase 3 real-data empty queue; engine/billing write guard; static
  no-billing-imports scan; Phase 4 bot behavior unchanged; entitlement boundary; migrations; transport outcome
  classification; channel health; config parsing and gates.

Regression at delivery: `telegram-bot` 159 run OK; `research-engine` 84 run OK (13 skipped, page archive not
committed, unchanged from Phase 5).

Not covered (limitations): real Telegram behavior, real channel permissions, media posts, multi-worker concurrency
beyond the atomic claim test, prolonged operation, load.
