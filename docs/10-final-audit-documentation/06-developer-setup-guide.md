# 06 Developer setup guide

Status labels: **VERIFIED** = run in Phase 10 on 2026-12-01 in a clean clone; **NOT VERIFIED** = needs credentials or infrastructure that were not used.

## Requirements

- Python 3.10 or newer (tested on 3.10.12, Linux). Standard library only: no `pip install` step exists.
- `git`. SQLite is bundled with Python. No Node, Docker or database server.
- OS: tested on Linux. macOS and Windows NOT VERIFIED.

## Clone and test (VERIFIED)

```bash
git clone https://github.com/NumberOneGamer/ai-intelligence-hub
cd ai-intelligence-hub
(cd research-engine  && python3 -m unittest discover -s tests)   # 84 tests, 13 skipped
(cd telegram-bot     && python3 -m unittest discover -s tests)   # 159 tests
(cd publishing       && python3 -m unittest discover -s tests)   # 81 tests
(cd admin-dashboard  && python3 -m unittest discover -s tests)   # 126 tests, about 1 minute
python3 -m unittest discover -s security-tests                   # 16 tests, run from the repo root
```

Running tests may create `research-engine/research-data/research.db` (ignored by git). Delete it before committing if you want a clean tree.

## Configuration

Copy values from the example files into your shell environment. Never commit a real `.env`. Full list: [07](07-environment-configuration-reference.md). Use throwaway values for local work:

```bash
export AIH_DB=/tmp/aih-dev.db
export AIH_ENV=development
```

Use the same `AIH_DB` for every component. Defaults differ (see doc 07) and will silently give you separate databases if you forget.

## Database initialization (VERIFIED against a temporary file)

There is no migration tool. Schemas are applied by each component when it opens the file.

```bash
cd research-engine && python3 -m aih.cli --db "$AIH_DB" --help     # research schema is applied on connect
cd ../publishing && python3 -m aihpub init-db                       # adds Phase 6 tables (also applies billing schema)
cd ../admin-dashboard && python3 -m aihadmin init-db                # adds admin tables
```

`aihpub init-db` and `aihadmin init-db` open the database through `publishing.open_db`, which applies the research, bot, **billing** and publishing schemas, so billing tables appear in any database those tools touch even though the bot never uses them. Without `AIH_DB`, `aihpub` uses an in-memory database and does nothing persistent.

Back up a real database before running `init-db` on it (L-06: migrations not validated on production-like data).

## Research engine (VERIFIED: help, candidate-add, claims commands start; no live fetch or LLM run)

```bash
cd research-engine
python3 -m aih.cli --db "$AIH_DB" candidate-add "Some Tool" --url https://example.com
python3 -m aih.cli --db "$AIH_DB" claims TL-0002           # list claims of a tool id
```

All commands: `candidate-add tool-add session-start collect extract-manual extract-ai claims claim-show mark-review verify dispute draft history export expire-sweep confidence`. `collect` fetches over the network (NOT VERIFIED in Phase 10). `extract-ai` needs `AIH_LLM_*` and a cap greater than 0 (NOT VERIFIED live). `verify` requires `--reviewer NAME --i-opened-the-source`; it is a human act, do not script it.

## Telegram bot

```bash
cd telegram-bot
python3 -m aihbot check            # VERIFIED: config and database check, no network
AIH_BOT_TOKEN=<dev-bot-token> python3 -m aihbot run    # NOT VERIFIED in Phase 10 (needs a token). Use a development bot, never the production bot.
```

Without a token, `run` exits with `AIH_BOT_TOKEN is not set` (VERIFIED). Do not set `AIH_PREMIUM_*` values: `run` refuses to start (`config.py`, VERIFIED by `check` error with a partial premium setting).

## Publishing (DISABLED by default)

```bash
cd publishing
python3 -m aihpub check            # VERIFIED
python3 -m aihpub queue            # VERIFIED
python3 -m aihpub failed           # VERIFIED
python3 -m aihpub health           # NOT VERIFIED (calls Telegram, needs token)
python3 -m aihpub worker-once      # needs AIH_PUB_ENABLED=true and a token; without a token it refuses (VERIFIED). Do not enable against real channels without the owner's per-post OK.
```

## Admin dashboard

```bash
cd admin-dashboard
export AIH_ADMIN_USER_IDS=123456789          # required by init-db/create-owner (VERIFIED: refuses without it)
python3 -m aihadmin check-config             # VERIFIED
python3 -m aihadmin init-db                  # VERIFIED
python3 -m aihadmin create-owner --username owner --telegram-id 123456789   # VERIFIED; prints a generated password once to the terminal
python3 -m aihadmin serve                    # NOT VERIFIED in Phase 10 (web layer covered by tests only)
```

Local http needs `AIHADM_SECURE_COOKIES=false`. A non-loopback `AIHADM_HOST` is refused unless `AIHADM_ALLOW_PUBLIC_BIND=true` (VERIFIED). Run it only on loopback behind an HTTPS reverse proxy (not provided).

## Background jobs

None are scheduled for you. The bot runs its maintenance loop inside `aihbot run`; the publishing worker is `aihpub worker-once` (run by cron or a service, none provided); research expiry is `aih.cli expire-sweep`. Billing expiration (`run_expiration`) has no entry point (L-03).

## Troubleshooting

| Symptom | Cause |
| --- | --- |
| `AIH_BOT_TOKEN is not set` | token comes only from the environment |
| `configuration error: premium settings are present ...` | remove `AIH_PREMIUM_*` variables; billing is blocked by design |
| `AIH_ADMIN_USER_IDS is required` | set numeric Telegram ids, comma separated |
| `AIHADM_HOST is not loopback` | keep 127.0.0.1 or set the public-bind flag behind HTTPS |
| Components see different data | different `AIH_DB` defaults |
| `database is locked` | one writer at a time; journal mode is `delete` (P8-F18) |
