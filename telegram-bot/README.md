# Telegram Bot Core (Phase 4)

Python 3 standard library only. Reads the Phase 3 research database. Documentation: `../docs/04-telegram-bot-core/` (report: PHASE-4-REPORT.md).

```sh
cd telegram-bot
python3 -m unittest discover -s tests     # 159 tests (88 was the Phase 4 baseline), Telegram mocked
python3 -m aihbot check                   # config and database check, no network
AIH_BOT_TOKEN=... python3 -m aihbot run   # long polling (use a development bot first)
```

Rules: the token comes from the environment only. The bot shows only tools that are editorially approved and backed by human-VERIFIED claims, so it shows an empty state until content is verified and approved. No payments, no publishing. `aihbot/devfixture.py` builds fake data for development only and must never be used on the real database.


Phase 5 adds offline billing services and `/paysupport`. See `../docs/05-premium-monetization/PHASE-5-REPORT.md` for blocked integration and exact current test results. The older 88-test count above is the Phase 4 baseline; the combined suite now runs 159 tests. `app.py` does not import billing, and `open_db` does not migrate it. Keep premium environment settings unset to run the free bot. `premium.env.example` is a reference, not an enabled deployment.
