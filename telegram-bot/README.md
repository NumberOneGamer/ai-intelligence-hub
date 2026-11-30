# Telegram Bot Core (Phase 4)

Python 3 standard library only. Reads the Phase 3 research database. Documentation: `../docs/04-telegram-bot-core/` (report: PHASE-4-REPORT.md).

```sh
cd telegram-bot
python3 -m unittest discover -s tests     # 88 tests, Telegram mocked
python3 -m aihbot check                   # config and database check, no network
AIH_BOT_TOKEN=... python3 -m aihbot run   # long polling (use a development bot first)
```

Rules: the token comes from the environment only. The bot shows only tools that are editorially approved and backed by human-VERIFIED claims, so it shows an empty state until content is verified and approved. No payments, no publishing. `aihbot/devfixture.py` builds fake data for development only and must never be used on the real database.
