"""Outbox: Telegram calls that follow a committed state change (notify, create link, remove member).
A job is written in the same transaction as the state change, so a crash after commit loses nothing. Failed jobs retry with
backoff and then stay FAILED and visible to admins. Jobs are idempotent by design (see provisioning.py)."""
import datetime as dt, json, logging, sqlite3
from . import audit
from .dbtx import tx
from .logsetup import event
from .telegram import TelegramError
from .timeutil import iso, utcnow
from .ui import Button, Reply, kb

log = logging.getLogger("aihbot.outbox")
MAX_ATTEMPTS = 8


class Outbox:
    def __init__(self, conn, client, provisioning, clock=utcnow):
        self.c, self.client, self.prov, self.clock = conn, client, provisioning, clock

    def run(self, limit=20):
        now = iso(self.clock())
        jobs = self.c.execute("SELECT * FROM billing_outbox WHERE status='PENDING' AND next_attempt_at<=? ORDER BY outbox_id LIMIT ?", (now, limit)).fetchall()
        stats = {"done": 0, "retry": 0, "failed": 0}
        for j in jobs:
            try:
                self._do(j)
                self._finish(j, "DONE", None)
                stats["done"] += 1
            except TelegramError as e:
                if j["kind"] == "NOTIFY" and e.code in (400, 403):          # user blocked the bot or chat is gone: not retryable
                    self._finish(j, "DONE", f"undeliverable code {e.code}"); stats["done"] += 1; continue
                stats["failed" if self._retry(j, f"telegram error code {e.code}") else "retry"] += 1
            except sqlite3.Error as e:
                event(log, logging.ERROR, "outbox database error", job=j["outbox_id"], error=type(e).__name__)
                stats["retry"] += 1
            except Exception as e:                # a malformed job must not block the jobs behind it (Phase 8 finding P8-F04)
                event(log, logging.ERROR, "outbox job error", job=j["outbox_id"], error=type(e).__name__)
                try:
                    stats["failed" if self._retry(j, f"unexpected {type(e).__name__}") else "retry"] += 1
                except sqlite3.Error:
                    stats["retry"] += 1
        return stats

    def _do(self, j):
        uid, payload = j["user_id"], json.loads(j["payload_json"])
        if j["kind"] == "NOTIFY":
            self.client.send_message(uid, payload["text"][:3500], Reply("", kb([Button("Membership", "m:mem")])).markup())
        elif j["kind"] == "PROVISION":
            outcome, link = self.prov.provision(uid)
            if outcome == "LINK":
                text = ("Here is your private link to the premium channel. It works for you only, and it expires soon.\n"
                        "Tap it, then tap 'Request to join'. You will be admitted automatically while your membership is active.\n"
                        "If it expires, open /membership and tap 'Get channel access'.")
                self.client.send_message(uid, text, {"inline_keyboard": [[{"text": "Open premium channel", "url": link}]]})
            elif outcome == "ALREADY_MEMBER":
                self.client.send_message(uid, "You are already a member of the premium channel.", None)
        elif j["kind"] == "REVOKE":
            self.prov.revoke(uid)

    def _finish(self, j, status, err):
        with tx(self.c):
            self.c.execute("UPDATE billing_outbox SET status=?, last_error=?, updated_at=? WHERE outbox_id=?", (status, err, iso(self.clock()), j["outbox_id"]))

    def _retry(self, j, err):
        n = j["attempts"] + 1
        with tx(self.c):
            if n >= MAX_ATTEMPTS:
                self.c.execute("UPDATE billing_outbox SET status='FAILED', attempts=?, last_error=?, updated_at=? WHERE outbox_id=?", (n, err[:300], iso(self.clock()), j["outbox_id"]))
                audit.record(self.c, "SYSTEM", None, "OUTBOX_FAILED", "outbox", j["outbox_id"], j["user_id"], self.clock, kind=j["kind"], error=err[:200])
                return True
            nxt = self.clock() + dt.timedelta(seconds=min(30 * 2 ** n, 3600))
            self.c.execute("UPDATE billing_outbox SET attempts=?, last_error=?, next_attempt_at=?, updated_at=? WHERE outbox_id=?", (n, err[:300], iso(nxt), iso(self.clock()), j["outbox_id"]))
        return False
