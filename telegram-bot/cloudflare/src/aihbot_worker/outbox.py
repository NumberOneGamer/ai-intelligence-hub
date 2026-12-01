"""Outbox runner: Telegram calls that follow a committed state change. Jobs are claimed with a lease (next_attempt_at pushed forward)
so overlapping cron runs do not double-send; failures back off and end as FAILED after MAX_ATTEMPTS, visible in the audit trail."""
import json

from .billing import audit_sql
from .db import D1Error
from .telegram import TelegramError
from .timeutil import add_days, iso, utcnow
import datetime as dt

MAX_ATTEMPTS = 8
LEASE_SECONDS = 120
MENU = {"inline_keyboard": [[{"text": "Membership", "callback_data": "m:mem"}]]}


class Outbox:
    def __init__(self, db, tg, config, clock=utcnow):
        self.db, self.tg, self.cfg, self.clock = db, tg, config, clock

    async def run(self, limit=8):
        now = self.clock()
        lease = iso(now + dt.timedelta(seconds=LEASE_SECONDS))
        res = await self.db.query("UPDATE billing_outbox SET next_attempt_at=?, updated_at=? WHERE outbox_id IN (SELECT outbox_id FROM billing_outbox WHERE status='PENDING' AND next_attempt_at<=? ORDER BY outbox_id LIMIT ?) RETURNING *",
                                  (lease, iso(now), iso(now), limit))
        stats = {"claimed": len(res.rows), "done": 0, "retry": 0, "failed": 0}
        for j in res.rows:
            try:
                await self._do(j)
                await self._finish(j, "DONE", None)
                stats["done"] += 1
            except TelegramError as e:
                if j["kind"] == "NOTIFY" and e.code in (400, 403):
                    await self._finish(j, "DONE", "undeliverable code %s" % e.code)
                    stats["done"] += 1
                else:
                    stats["failed" if await self._retry(j, "telegram error code %s" % e.code) else "retry"] += 1
            except D1Error:
                stats["retry"] += 1                        # lease expires, the job is picked up again
            except Exception as e:                         # a malformed job must not block the jobs behind it
                stats["failed" if await self._retry(j, "unexpected %s" % type(e).__name__) else "retry"] += 1
        return stats

    async def _do(self, j):
        uid, payload = j["user_id"], json.loads(j["payload_json"])
        if j["kind"] == "NOTIFY":
            await self.tg.send_message(uid, payload["text"][:3500], MENU)
        elif j["kind"] == "PROVISION":
            await self._provision(uid)
        elif j["kind"] == "REVOKE":
            await self._revoke(uid)

    async def _provision(self, uid):
        if not self.cfg.channel_id:
            return
        m = await self.db.first("SELECT * FROM billing_membership WHERE user_id=?", (uid,))
        now = self.clock()
        if m is None or m["status"] not in ("ACTIVE", "EXPIRING_SOON", "CANCELLED") or m["expires_at"] <= iso(now):
            return                                         # not entitled any more: no link
        link = await self.tg.call("createChatInviteLink", {"chat_id": self.cfg.channel_id, "name": ("u%s" % uid)[:32], "creates_join_request": True,
                                                            "expire_date": int((now + dt.timedelta(hours=24)).timestamp())})
        url = link["invite_link"]
        import hashlib
        ref = hashlib.sha256(url.encode()).hexdigest()[:10]
        await self.db.execute("INSERT INTO billing_access_provisioning(user_id,membership_id,telegram_channel_id,invite_link,invite_link_reference,status,link_expires_at,created_at) VALUES(?,?,?,?,?,'LINK_ISSUED',?,?)",
                              (uid, m["membership_id"], str(self.cfg.channel_id), url, ref, iso(now + dt.timedelta(hours=24)), iso(now)))
        await self.tg.send_message(uid, "Here is your private link to the premium channel. It works for you only, and it expires soon.\nTap it, then tap 'Request to join'. You will be admitted automatically while your membership is active.",
                                   {"inline_keyboard": [[{"text": "Open premium channel", "url": url}]]})

    async def _revoke(self, uid):
        if not self.cfg.channel_id:
            return
        m = await self.db.first("SELECT status, expires_at FROM billing_membership WHERE user_id=?", (uid,))
        if m is not None and m["status"] in ("ACTIVE", "EXPIRING_SOON", "CANCELLED") and m["expires_at"] > iso(self.clock()):
            return                                         # renewed in the meantime: keep access
        try:
            await self.tg.call("banChatMember", {"chat_id": self.cfg.channel_id, "user_id": uid})
            await self.tg.call("unbanChatMember", {"chat_id": self.cfg.channel_id, "user_id": uid, "only_if_banned": True})
        except TelegramError as e:
            if e.code not in (400,):                       # 400: not a member, nothing to remove
                raise
        await self.db.execute("UPDATE billing_access_provisioning SET status='REMOVED', revoked_at=? WHERE user_id=? AND status IN ('LINK_ISSUED','JOINED')", (iso(self.clock()), uid))

    async def _finish(self, j, status, err):
        await self.db.execute("UPDATE billing_outbox SET status=?, last_error=?, updated_at=? WHERE outbox_id=?", (status, err, iso(self.clock()), j["outbox_id"]))

    async def _retry(self, j, err):
        n = j["attempts"] + 1
        now = self.clock()
        if n >= MAX_ATTEMPTS:
            await self.db.batch([("UPDATE billing_outbox SET status='FAILED', attempts=?, last_error=?, updated_at=? WHERE outbox_id=?", (n, err[:300], iso(now), j["outbox_id"])),
                                 audit_sql("SYSTEM", None, "OUTBOX_FAILED", "outbox", j["outbox_id"], j["user_id"], now, kind=j["kind"], error=err[:200])])
            return True
        nxt = now + dt.timedelta(seconds=min(30 * 2 ** n, 3600))
        await self.db.execute("UPDATE billing_outbox SET attempts=?, last_error=?, next_attempt_at=?, updated_at=? WHERE outbox_id=?", (n, err[:300], iso(nxt), iso(now), j["outbox_id"]))
        return False
