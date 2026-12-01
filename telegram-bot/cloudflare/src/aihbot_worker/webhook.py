"""Telegram webhook handler. Pure async logic: takes (method, headers, body_text) and returns (status, text). The Worker entry adapts it.

Contract with Telegram: a 2xx means "do not resend". So 2xx is returned only after the update was durably handled or recognised as already
handled. Any database or Telegram failure while handling returns 5xx and releases the dedupe claim, so Telegram retries."""
import hmac
import json

from .billing import Billing, BillingUnavailable, valid_user_id
from .db import D1Error
from .telegram import TelegramError
from .timeutil import iso, utcnow
import datetime as dt

MAX_BODY = 256 * 1024
STALE_CLAIM_SECONDS = 120

HELP = ("AI Intelligence Hub bot (Cloudflare Workers build).\n/membership - premium membership\n/paysupport - payment help\n/help - this message")


class Webhook:
    def __init__(self, db, tg, config, clock=utcnow):
        self.db, self.tg, self.cfg, self.clock = db, tg, config, clock
        self.billing = Billing(db, config, clock)

    async def handle(self, method, headers, body_text):
        if method != "POST":
            return 405, "method not allowed"
        if not self.cfg.webhook_secret or not self.cfg.bot_token:
            return 503, "not configured"                  # fail closed: never accept updates without a secret to check
        got = headers.get("x-telegram-bot-api-secret-token") or ""
        if not hmac.compare_digest(got.encode(), self.cfg.webhook_secret.encode()):
            return 403, "forbidden"
        if body_text is None or len(body_text) > MAX_BODY:
            return 413, "too large"
        try:
            update = json.loads(body_text)
        except ValueError:
            return 400, "bad json"
        uid = update.get("update_id") if isinstance(update, dict) else None
        if not isinstance(uid, int) or isinstance(uid, bool) or uid < 0:
            return 400, "bad update"
        try:
            claim = await self._claim(uid)
            if claim == "DONE":
                return 200, "duplicate"
            if claim == "BUSY":
                return 503, "in progress"
            try:
                await self._dispatch(update)
            except BaseException:
                await self._release(uid)
                raise
            await self.db.execute("UPDATE processed_update SET status='DONE', finished_at=? WHERE update_id=?", (iso(self.clock()), uid))
            return 200, "ok"
        except (D1Error, TelegramError):
            return 500, "retry"                            # transient: Telegram will resend the same update_id

    async def _claim(self, uid):
        now = self.clock()
        res = await self.db.execute("INSERT OR IGNORE INTO processed_update(update_id,status,received_at) VALUES(?, 'PROCESSING', ?)", (uid, iso(now)))
        if res.changes:
            return "NEW"
        row = await self.db.first("SELECT status, received_at FROM processed_update WHERE update_id=?", (uid,))
        if row is None:
            return "BUSY"
        if row["status"] == "DONE":
            return "DONE"
        if row["received_at"] <= iso(now - dt.timedelta(seconds=STALE_CLAIM_SECONDS)):        # a crashed earlier attempt: take over (handlers are idempotent)
            res = await self.db.execute("UPDATE processed_update SET received_at=? WHERE update_id=? AND status='PROCESSING' AND received_at=?", (iso(now), uid, row["received_at"]))
            return "NEW" if res.changes else "BUSY"
        return "BUSY"

    async def _release(self, uid):
        try:
            await self.db.execute("DELETE FROM processed_update WHERE update_id=? AND status='PROCESSING'", (uid,))
        except D1Error:
            pass

    async def _dispatch(self, u):
        if "pre_checkout_query" in u:
            q = u["pre_checkout_query"]
            ok, err = await self.billing.pre_checkout(q)
            await self.tg.answer_pre_checkout(q["id"], ok, err)           # inside the request: Telegram allows 10 s
        elif "message" in u and isinstance(u["message"], dict):
            msg = u["message"]
            frm = msg.get("from") if isinstance(msg.get("from"), dict) else {}
            if "successful_payment" in msg:
                outcome, _ = await self.billing.process_successful_payment(frm.get("id"), msg["successful_payment"])
                return outcome
            await self._message(msg, frm)
        elif "chat_join_request" in u:
            await self._join_request(u["chat_join_request"])
        # other update types (callback_query, chat_member, ...) are acknowledged and ignored in this build

    async def _message(self, msg, frm):
        uid, chat = frm.get("id"), (msg.get("chat") or {}).get("id")
        text = msg.get("text")
        if not valid_user_id(uid) or not isinstance(text, str) or (msg.get("chat") or {}).get("type") != "private":
            return
        cmd = text.split()[0].split("@")[0].lower() if text.startswith("/") else ""
        now = iso(self.clock())
        await self.db.execute("INSERT INTO bot_user(user_id,first_seen_at,last_seen_at) VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET last_seen_at=excluded.last_seen_at", (uid, now, now))
        if cmd == "/membership":
            await self._membership(uid, chat)
        elif cmd == "/paysupport":
            who = self.cfg.support_contact or "the bot owner"
            await self.tg.send_message(chat, "Payment problems: contact %s and include your payment reference (shown with your invoice). No refund is promised by this bot; refund handling is decided by the owner." % who)
        else:
            await self.tg.send_message(chat, HELP)

    async def _membership(self, uid, chat):
        try:
            payment, plan = await self.billing.start_checkout(uid)
        except BillingUnavailable as e:
            await self.tg.send_message(chat, str(e))
            return
        try:
            await self.tg.send_invoice(chat, self.billing.invoice_params(payment, plan))
        except TelegramError as e:
            if not e.transient:                            # a permanent send failure: cancel so the user is not left with a dead pending invoice
                await self.billing.cancel_pending(payment["payment_id"], uid)
                await self.tg.send_message(chat, "We could not create the invoice. Nothing was charged. Please try again later.")
                return
            raise

    async def _join_request(self, r):
        uid = (r.get("from") or {}).get("id")
        chat = (r.get("chat") or {}).get("id")
        if not valid_user_id(uid) or chat is None or str(chat) != str(self.cfg.channel_id):
            return
        m = await self.db.first("SELECT status, expires_at FROM billing_membership WHERE user_id=?", (uid,))
        ok = m is not None and m["status"] in ("ACTIVE", "EXPIRING_SOON", "CANCELLED") and m["expires_at"] > iso(self.clock())
        await self.tg.call("approveChatJoinRequest" if ok else "declineChatJoinRequest", {"chat_id": chat, "user_id": uid})
        if ok:
            await self.db.execute("UPDATE billing_access_provisioning SET status='JOINED', provisioned_at=? WHERE user_id=? AND status='LINK_ISSUED'", (iso(self.clock()), uid))
