"""Counts D1 calls (round trips) and rows per webhook scenario using the real SQL on a SQLite-backed FakeD1. Free plan limit: 50 queries per invocation."""
import asyncio, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tests"))
from fakes import FakeD1, FakeTelegram, Clock, make_config
from aihbot_worker.db import Database
from aihbot_worker.webhook import Webhook
from aihbot_worker.cron import maintain

raw, tg, clock, cfg = FakeD1(), FakeTelegram(), Clock(), make_config()
db = Database(raw); w = Webhook(db, tg, cfg, clock)
H = {"x-telegram-bot-api-secret-token": "s3cret-value"}


def go(update):
    db.reset_usage()
    s, _ = asyncio.run(w.handle("POST", H, json.dumps(update)))
    return s, db.usage()


def row(name, r):
    print("%-34s status=%s %s" % (name, r[0], r[1]))


row("/membership (new invoice)", go({"update_id": 1, "message": {"from": {"id": 7}, "chat": {"id": 7, "type": "private"}, "text": "/membership"}}))
payload = raw.c.execute("select telegram_payment_payload from billing_payment").fetchone()[0]
row("pre_checkout_query", go({"update_id": 2, "pre_checkout_query": {"id": "q", "from": {"id": 7}, "currency": "XTR", "total_amount": 250, "invoice_payload": payload}}))
sp = {"update_id": 3, "message": {"from": {"id": 7}, "chat": {"id": 7, "type": "private"}, "successful_payment": {"currency": "XTR", "total_amount": 250, "invoice_payload": payload, "telegram_payment_charge_id": "c1"}}}
row("successful_payment", go(sp))
sp["update_id"] = 4
row("successful_payment (duplicate)", go(sp))
row("/help", go({"update_id": 5, "message": {"from": {"id": 7}, "chat": {"id": 7, "type": "private"}, "text": "/help"}}))
db.reset_usage(); asyncio.run(maintain(db, tg, cfg, clock)); print("%-34s %s" % ("cron maintain (2 outbox jobs)", db.usage()))
