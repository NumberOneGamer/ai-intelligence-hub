"""Test doubles. FakeD1 mimics the D1 binding surface (prepare/bind/all/run/batch/exec) on a real in-memory SQLite database loaded from the
real migration file, so the SQL, triggers and constraints under test are the production ones. It is NOT D1: see docs/hosting for what stays unverified."""
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
MIGRATION = os.path.join(HERE, "..", "migrations", "0001_init.sql")


class Meta(dict):
    pass


class Res:
    def __init__(self, rows, meta):
        self.results, self.meta = rows, meta


class Stmt:
    def __init__(self, db, sql, params=()):
        self.db, self.sql, self.params = db, sql, params

    def bind(self, *p):
        return Stmt(self.db, self.sql, p)

    async def all(self):
        return self.db._run(self.sql, self.params, atomic=True)

    run = all


class FakeD1:
    def __init__(self):
        self.c = sqlite3.connect(":memory:", isolation_level=None)
        import glob, pathlib
        for mig in sorted(glob.glob(os.path.join(os.path.dirname(MIGRATION), "*.sql"))):
            self.c.executescript(pathlib.Path(mig).read_text())
        import aihbot_worker.webhook as _w; _w._LIMITER.events.clear()      # the isolate-level limiter must not leak between tests
        self.fail_next = None          # set to an Exception to make the next call fail (simulates a D1 outage)
        self.calls = 0

    def prepare(self, sql):
        return Stmt(self, sql)

    def _run(self, sql, params, atomic):
        self.calls += 1
        if self.fail_next:
            e, self.fail_next = self.fail_next, None
            raise e
        before = self.c.total_changes
        try:
            if atomic:
                self.c.execute("BEGIN")
            cur = self.c.execute(sql, params)
            cols = [d[0] for d in cur.description] if cur.description else []
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
            if atomic:
                self.c.execute("COMMIT")
        except sqlite3.IntegrityError as e:
            if atomic:
                self.c.execute("ROLLBACK")
            raise Exception("D1_ERROR: %s: SQLITE_CONSTRAINT" % e)
        except Exception:
            if atomic and self.c.in_transaction:
                self.c.execute("ROLLBACK")
            raise
        return Res(rows, Meta(changes=self.c.total_changes - before, last_row_id=None, rows_read=len(rows), rows_written=0, duration=0))

    async def batch(self, stmts):
        if self.fail_next:
            e, self.fail_next = self.fail_next, None
            raise e
        self.calls += 1
        out = []
        self.c.execute("BEGIN")
        try:
            for s in stmts:
                out.append(self._run(s.sql, s.params, atomic=False))
            self.c.execute("COMMIT")
        except sqlite3.IntegrityError as e:
            self.c.execute("ROLLBACK")
            raise Exception("D1_ERROR: %s: SQLITE_CONSTRAINT" % e)
        except Exception:
            if self.c.in_transaction:
                self.c.execute("ROLLBACK")
            raise
        return out

    async def exec(self, sql):
        self.c.executescript(sql)


class FakeTelegram:
    def __init__(self):
        self.calls, self.fail = [], {}

    async def call(self, method, params=None):
        self.calls.append((method, params or {}))
        f = self.fail.get(method)
        if f:
            raise f
        if method == "createChatInviteLink":
            return {"invite_link": "https://t.me/+fakelink%d" % len(self.calls)}
        if method == "refundStarPayment":
            return True
        if method == "getChatMember":
            return {"status": getattr(self, "members", {}).get(params["user_id"], "left")} if getattr(self, "members", None) is not None else {}
        return {}

    async def refund_star_payment(self, user_id, charge_id):
        return await self.call("refundStarPayment", {"user_id": user_id, "telegram_payment_charge_id": charge_id})

    async def send_message(self, chat_id, text, reply_markup=None, parse_mode=None):
        r = await self.call("sendMessage", {"chat_id": chat_id, "text": text, "reply_markup": reply_markup})
        return {"message_id": len(self.calls) + 100}

    async def delete_message(self, chat_id, message_id):
        return await self.call("deleteMessage", {"chat_id": chat_id, "message_id": message_id})

    async def edit_message_text(self, chat_id, message_id, text, reply_markup=None, parse_mode=None):
        return await self.call("editMessageText", {"chat_id": chat_id, "message_id": message_id, "text": text, "reply_markup": reply_markup})

    async def answer_callback_query(self, qid, text=None):
        return await self.call("answerCallbackQuery", {"id": qid, "text": text})

    async def answer_pre_checkout(self, qid, ok, err=None):
        return await self.call("answerPreCheckoutQuery", {"id": qid, "ok": ok, "error": err})

    async def send_invoice(self, chat_id, params):
        return await self.call("sendInvoice", dict(params, chat_id=chat_id))

    def methods(self):
        return [m for m, _ in self.calls]


class Clock:
    def __init__(self):
        import datetime as dt
        self.t = dt.datetime(2026, 12, 1, 12, 0, 0, tzinfo=dt.timezone.utc)

    def __call__(self):
        return self.t

    def advance(self, **kw):
        import datetime as dt
        self.t += dt.timedelta(**kw)


def make_config(**over):
    from aihbot_worker.config import Config
    env = dict(TELEGRAM_BOT_TOKEN="123456:TESTTOKENTESTTOKENTESTTOKEN12", TELEGRAM_WEBHOOK_SECRET="s3cret-value", PREMIUM_PLAN_ID="premium30",
               PREMIUM_STARS_PRICE="250", PREMIUM_DURATION_DAYS="30", PREMIUM_CHANNEL_ID="-1001", SUPPORT_CONTACT="@support_test")
    env.update(over)
    return Config(env)
