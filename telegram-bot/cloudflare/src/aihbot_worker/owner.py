"""Owner-only Telegram commands. The owner is ONE numeric Telegram id (OWNER_TELEGRAM_ID). Fail closed: no id configured, a non-int sender,
a non-private chat or any other id means the command is not recognised at all (the caller falls through to the normal bot, which answers
"unknown command"), so a stranger cannot even learn these commands exist. No usernames are ever compared; usernames can be changed by anyone.
Every state change writes an audit row. Replies carry user ids and counts only, never message text."""
import re

from .billing import audit_sql, outbox_sql, valid_user_id
from .refunds import RefundError, Refunds
from .timeutil import add_days, iso, utcnow
from .telegram import TelegramError

OWNER_COMMANDS = ("admin", "status", "users", "payments", "grant", "revoke", "refund")
_CMD = re.compile(r"^/([A-Za-z0-9_]{1,32})(?:@[A-Za-z0-9_]{3,64})?(?:\s+(.*))?$", re.S)

HELP = ("Owner commands (only you can use these):\n"
        "/status  users, premium members, payments, refunds, queue health\n"
        "/users  recent users (ids only)\n"
        "/payments <user_id>  that user's payments and membership\n"
        "/grant <user_id> [days]  give premium days (default 30, max 366), audited\n"
        "/revoke <user_id>  end premium access now, audited\n"
        "/refund <payment_id> [reason]  refund a paid payment through Telegram (needs REFUNDS_ENABLED)\n"
        "Broadcast does not exist in this bot, so there is nothing to turn off.")


def is_owner(cfg, msg):
    frm, chat = msg.get("from"), msg.get("chat")
    uid = frm.get("id") if isinstance(frm, dict) else None
    return (cfg.owner_id is not None and isinstance(uid, int) and not isinstance(uid, bool) and uid == cfg.owner_id
            and isinstance(chat, dict) and chat.get("type") == "private" and chat.get("id") == uid and not frm.get("is_bot"))


def parse_owner_command(msg):
    text = msg.get("text")
    if not isinstance(text, str):
        return None
    m = _CMD.match(text.strip())
    if not m or m.group(1).lower() not in OWNER_COMMANDS:
        return None
    return m.group(1).lower(), (m.group(2) or "").strip()


class OwnerCommands:
    def __init__(self, db, tg, cfg, clock=utcnow):
        self.db, self.tg, self.cfg, self.clock = db, tg, cfg, clock
        self.refunds = Refunds(db, tg, cfg, clock)

    async def handle(self, msg):
        cmd, args = parse_owner_command(msg)
        owner = self.cfg.owner_id
        try:
            text = await getattr(self, "c_" + cmd)(owner, args)
        except RefundError as e:
            text = str(e)
        except PermissionError:
            return None
        await self.tg.send_message(owner, text)

    async def c_admin(self, owner, args):
        return HELP

    async def c_status(self, owner, args):
        t = iso(self.clock())
        q = lambda sql, p=(): self.db.value(sql, p)
        users = await q("SELECT count(*) FROM bot_user")
        blocked = await q("SELECT count(*) FROM bot_user WHERE status='BLOCKED'")
        active7 = await q("SELECT count(*) FROM bot_user WHERE last_seen_at >= ?", (iso(add_days(self.clock(), -7)),))
        prem = await q("SELECT count(*) FROM billing_membership WHERE status IN ('ACTIVE','EXPIRING_SOON','CANCELLED') AND expires_at > ?", (t,))
        paid = await q("SELECT count(*) FROM billing_payment WHERE status='PAID'")
        review = await q("SELECT count(*) FROM billing_payment WHERE status='REVIEW'")
        pend = await q("SELECT count(*) FROM billing_payment WHERE status='PENDING'")
        ref = await self.db.all("SELECT status, count(*) AS n FROM billing_refund GROUP BY status")
        outq = await self.db.all("SELECT status, count(*) AS n FROM billing_outbox GROUP BY status")
        tools = await q("SELECT count(*) FROM tool WHERE editorial_status IN ('APPROVED','PUBLISHED') AND is_illustrative=0")
        return ("Status (UTC %s)\nUsers: %s (active 7d: %s, blocked: %s)\nPremium members now: %s\nPayments: paid %s, review %s, pending %s\n"
                "Refunds: %s\nOutbox: %s\nPublished tools: %s\nBilling on: %s, refunds on: %s, premium channel set: %s"
                % (t[:16], users, active7, blocked, prem, paid, review, pend, ", ".join("%s %s" % (r["status"], r["n"]) for r in ref) or "none",
                   ", ".join("%s %s" % (r["status"], r["n"]) for r in outq) or "empty", tools,
                   "yes" if self.cfg.billing_ready() else "no", "yes" if self.cfg.refunds_enabled else "no", "yes" if self.cfg.channel_id else "no"))

    async def c_users(self, owner, args):
        rows = await self.db.all("SELECT user_id, last_seen_at, status FROM bot_user ORDER BY last_seen_at DESC LIMIT 15")
        return "Recent users (id, last seen UTC, status):\n" + ("\n".join("%s  %s  %s" % (r["user_id"], r["last_seen_at"][:16], r["status"]) for r in rows) or "none")

    async def c_payments(self, owner, args):
        uid = self._uid(args)
        pays = await self.db.all("SELECT payment_id, status, total_amount, paid_at, created_at FROM billing_payment WHERE user_id=? ORDER BY payment_id DESC LIMIT 10", (uid,))
        m = await self.db.first("SELECT status, source, expires_at FROM billing_membership WHERE user_id=?", (uid,))
        lines = ["User %s" % uid, "Membership: %s" % ("none" if m is None else "%s (%s) until %s" % (m["status"], m["source"], (m["expires_at"] or "")[:16]))]
        lines += ["Payment %s: %s, %s Stars, %s" % (p["payment_id"], p["status"], p["total_amount"], (p["paid_at"] or p["created_at"])[:16]) for p in pays]
        return "\n".join(lines)

    async def c_grant(self, owner, args):
        parts = args.split()
        if not parts or len(parts) > 2:
            raise RefundError("Usage: /grant <user_id> [days]")
        uid = self._uid(parts[0])
        days = 30
        if len(parts) == 2:
            if not parts[1].isdigit() or not 1 <= int(parts[1]) <= 366:
                raise RefundError("Days must be a whole number from 1 to 366.")
            days = int(parts[1])
        if not self.cfg.plan_id:
            raise RefundError("No plan is configured, so premium cannot be granted.")
        if await self.db.first("SELECT 1 AS x FROM bot_user WHERE user_id=?", (uid,)) is None:
            raise RefundError("User %s has never used the bot." % uid)
        plan = await self.db.first("SELECT plan_id FROM billing_plan WHERE plan_id=?", (self.cfg.plan_id,))
        if plan is None:
            raise RefundError("The plan row does not exist yet (it is created with the first checkout). Cannot grant before that.")
        now = self.clock()
        t = iso(now)
        m = await self.db.first("SELECT status, expires_at FROM billing_membership WHERE user_id=?", (uid,))
        base = now
        if m is not None and m["expires_at"] and m["expires_at"] > t and m["status"] in ("ACTIVE", "EXPIRING_SOON", "CANCELLED"):
            from .timeutil import parse
            base = parse(m["expires_at"])
        exp = iso(add_days(base, days))
        st = [("INSERT INTO billing_membership(user_id,plan_id,status,source,starts_at,expires_at,created_at,updated_at) VALUES(?,?,'ACTIVE','ADMIN_GRANT',?,?,?,?) "
               "ON CONFLICT(user_id) DO UPDATE SET status='ACTIVE', source='ADMIN_GRANT', expires_at=excluded.expires_at, cancelled_at=NULL, updated_at=excluded.updated_at", (uid, plan["plan_id"], t, exp, t, t)),
              ("INSERT INTO billing_entitlement(user_id,entitlement_type,status,granted_at,expires_at) VALUES(?,'PREMIUM','ACTIVE',?,?) "
               "ON CONFLICT(user_id,entitlement_type) DO UPDATE SET status='ACTIVE', expires_at=excluded.expires_at, revoked_at=NULL", (uid, t, exp)),
              audit_sql("ADMIN", owner, "MEMBERSHIP_ADMIN_GRANT", "membership", uid, uid, now, days=days, expires_at=exp),
              outbox_sql("NOTIFY", uid, "grant:%s:%s" % (uid, t), {"text": "Your premium membership is active until %s (UTC)." % exp[:10]}, now)]
        if self.cfg.channel_id:
            st.append(outbox_sql("PROVISION", uid, "prov:grant:%s:%s" % (uid, t), {}, now))
        await self.db.batch(st)
        return "Granted %s days to %s. Premium until %s UTC." % (days, uid, exp[:16])

    async def c_revoke(self, owner, args):
        uid = self._uid(args)
        now = self.clock()
        t = iso(now)
        res = await self.db.batch([
            ("UPDATE billing_membership SET status='EXPIRED', expires_at=?, updated_at=? WHERE user_id=? AND status IN ('ACTIVE','EXPIRING_SOON','CANCELLED')", (t, t, uid)),
            ("UPDATE billing_entitlement SET status='REVOKED', revoked_at=? WHERE user_id=? AND status='ACTIVE'", (t, uid)),
            audit_sql("ADMIN", owner, "MEMBERSHIP_ADMIN_REVOKE", "membership", uid, uid, now),
            outbox_sql("REVOKE", uid, "revoke:admin:%s:%s" % (uid, t), {}, now)])
        return ("Premium access ended for %s." % uid) if res[0].changes else "User %s had no active premium; nothing changed (audit row written)." % uid

    async def c_refund(self, owner, args):
        parts = args.split(None, 1)
        if not parts or not parts[0].isdigit():
            raise RefundError("Usage: /refund <payment_id> [reason]  (find the id with /payments <user_id>)")
        outcome, text = await self.refunds.refund_payment(owner, int(parts[0]), parts[1] if len(parts) > 1 else "")
        return text

    @staticmethod
    def _uid(s):
        s = (s or "").strip()
        if not s.isdigit() or not valid_user_id(int(s)):
            raise RefundError("Give a numeric Telegram user id.")
        return int(s)
