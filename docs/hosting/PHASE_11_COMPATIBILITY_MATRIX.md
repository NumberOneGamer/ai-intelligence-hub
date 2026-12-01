# Phase 11 compatibility matrix (Gate B)

Runtime tested locally with `uv run pywrangler dev` (workerd, Pyodide Python 3.14.2, `compatibility_date = 2026-11-01`, flag `python_workers`), pywrangler 1.17.9, wrangler 4.169.1. Local only. Nothing ran on Cloudflare's network.

| Need | Result | Evidence |
|---|---|---|
| stdlib: json, hmac, hashlib, secrets, datetime, re, sqlite3, threading, ssl | imports and works | PoC (not committed) and the integration run |
| Third-party packages | none needed | worker is stdlib plus the `workers` runtime module |
| Outbound HTTPS (`workers.fetch`) | works (PoC: api.telegram.org answered 401 for a fake token) | PoC |
| Request headers, body | works, secret header readable | integration test |
| D1 `prepare/bind/all/run/batch/exec` | works on local D1 | integration test |
| D1 triggers with RAISE(ABORT) | enforced (`SQLITE_CONSTRAINT`) | PoC + migration |
| Partial unique indexes, ON CONFLICT upsert, RETURNING, `changes()` in a batch | work | unit + integration tests |
| `sqlite_version()` | not authorized in D1 | PoC (not used) |
| Cron handler | works via `--test-scheduled` | integration test |
| Import from sibling/parent folders | NOT bundled | PoC; worker is self-contained |

Bundle (reported by pywrangler): 160.29 KiB total, of which 111.76 KiB are vendored runtime modules. Limit is 64 MiB uncompressed (Workers limits page).

Not ported (so not in this matrix as compatible): research-engine imports (`aih.db`, `aih.enums`), taxonomy doc read, content screens. These need a content-table migration and an async port; see PHASE_11_FINAL_REPORT.md.

NOT VERIFIED: behaviour on Cloudflare's real network, real D1 latency, real CPU time.
