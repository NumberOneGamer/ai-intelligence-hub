"""Owner-only Telegram commands. The owner is ONE numeric Telegram id (OWNER_TELEGRAM_ID). Fail closed: no id configured, a non-int sender,
a non-private chat or any other id means the command is not recognised at all (the caller falls through to the normal bot, which answers
"unknown command"), so a stranger cannot even learn these commands exist. No usernames are ever compared; usernames can be changed by anyone.
Every state change writes an audit row. Replies carry user ids and counts only, never message text."""
import re

from .billing import audit_sql, outbox_sql, valid_user_id
from .refunds import RefundError, Refunds
from .timeutil import add_days, iso, utcnow
from .telegram import TelegramError
from .publishing import PubError, Publisher
from .content import ContentService
from .access import AccessPolicy
from . import fmt

OWNER_COMMANDS = ("admin", "status", "users", "payments", "grant", "revoke", "refund", "dryrun", "post", "approve", "cancelpost", "unpublish", "publog",
                  "pending", "claims", "verify", "approve_tool", "hide_tool")
_CMD = re.compile(r"^/([A-Za-z0-9_]{1,32})(?:@[A-Za-z0-9_]{3,64})?(?:\s+(.*))?$", re.S)

HELP = ("👑 <b>Owner commands</b> (only you can use these)\n"
        "\n<b>People and money</b>\n"
        "📊 /status  users, premium members, payments, refunds, queue health\n"
        "👥 /users  recent users (ids only)\n"
        "💳 /payments &lt;user_id&gt;  that user's payments and membership\n"
        "🎁 /grant &lt;user_id&gt; [days]  give premium days (default 30, max 366), audited\n"
        "⛔ /revoke &lt;user_id&gt;  end premium access now, audited\n"
        "↩️ /refund &lt;payment_id&gt; [reason]  refund a paid payment through Telegram (needs REFUNDS_ENABLED)\n"
        "\n<b>Content</b>\n"
        "👀 /dryrun &lt;tool_slug&gt; public|premium  show exactly what would be posted, sends nothing\n"
        "📝 /post &lt;tool_slug&gt; public|premium  make a draft (only for verified, approved tools)\n"
        "✅ /approve &lt;post_id&gt;  queue a draft; the 5-minute job sends it only if PUB_ENABLED=true\n"
        "🚫 /cancelpost &lt;post_id&gt;, 🗑 /unpublish &lt;post_id&gt; (deletes the channel message), 🗂 /publog  list posts, channels, message ids\n"
        "\n<b>Verification</b>\n"
        "🧪 /pending  tools waiting for your verification, with what they still need\n"
        "📋 /claims &lt;tool_slug&gt;  the researched claims of one tool, so you can check them against the official site\n"
        "🔍 /verify &lt;tool_slug&gt;  mark that tool's proposed claims verified. Only you can do this; nothing is auto-verified\n"
        "✅ /approve_tool &lt;tool_slug&gt;  show a verified tool in the library. This does NOT post it: posting is /post then /approve &lt;post_id&gt;\n"
        "🙈 /hide_tool &lt;tool_slug&gt;  take a tool out of the library again\n"
        "\n📣 Broadcast does not exist in this bot, so there is nothing to turn off.")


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
        self.pub = Publisher(db, tg, cfg, ContentService(db, AccessPolicy(db, clock)), clock)

    async def handle(self, msg):
        cmd, args = parse_owner_command(msg)
        owner = self.cfg.owner_id
        try:
            text = await getattr(self, "c_" + cmd)(owner, args)
        except (RefundError, PubError) as e:
            text = str(e)
        except PermissionError:
            return None
        if not fmt.validate(text):
            text = fmt.screen(text)
        await self.tg.send_message(owner, text, parse_mode="HTML" if fmt.validate(text) else None)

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

    async def c_dryrun(self, owner, args):
        slug, key = self._slugkey(args)
        return await self.pub.dry_run(owner, slug, key)

    async def c_post(self, owner, args):
        slug, key = self._slugkey(args)
        pid, text = await self.pub.draft(owner, slug, key)
        return "Draft %s created for the %s channel. Nothing is sent yet. Preview:\n\n%s\n\n/approve %s to queue it." % (pid, key, text, pid)

    async def c_approve(self, owner, args):
        await self.pub.approve(owner, self._pid(args))
        return "Post %s queued. It is sent by the 5-minute job only if PUB_ENABLED=true (now: %s)." % (args.strip(), "yes" if self.cfg.pub_enabled else "no")

    async def c_cancelpost(self, owner, args):
        await self.pub.cancel(owner, self._pid(args))
        return "Post %s cancelled." % args.strip()

    async def c_unpublish(self, owner, args):
        await self.pub.unpublish(owner, self._pid(args))
        return "Post %s deleted from its channel and marked UNPUBLISHED." % args.strip()

    async def c_publog(self, owner, args):
        rows = await self.pub.log()
        return "Posts (id, tool, channel, status, message id):\n" + ("\n".join("%s  %s  %s  %s  %s" % (r["post_id"], r["subject_slug"], r["channel_key"], r["status"], r["message_id"] or "-") for r in rows) or "none")

    # ---------- content: the owner is the only human who can verify a claim ----------
    async def c_pending(self, owner, args):
        rows = await self.db.all(
            "SELECT t.slug, t.verification_status, t.editorial_status, "
            " (SELECT count(*) FROM claim c WHERE c.tool_id=t.tool_id AND c.state='PROPOSED') proposed, "
            " (SELECT count(*) FROM claim c WHERE c.tool_id=t.tool_id AND c.state='VERIFIED' AND c.field_path LIKE 'description%') desc_ok, "
            " (SELECT count(*) FROM claim c WHERE c.tool_id=t.tool_id AND c.state='VERIFIED' AND (c.field_path LIKE 'pricing_details%' OR c.field_path='free_plan_available')) price_ok "
            "FROM tool t ORDER BY t.slug")
        if not rows:
            return "No tools loaded yet. Run scripts/load_content_to_d1.py and apply content.sql to this database."
        out = ["🧪 <b>Tools</b>", ""]
        for r in rows:
            icon = "✅" if r["editorial_status"] == "APPROVED" else ("🔍" if r["verification_status"] == "VERIFIED" else "🧪")
            out.append("%s <b>%s</b> - %s / %s, %d proposed, description %s, pricing %s"
                       % (icon, fmt.esc(r["slug"]), fmt.esc(r["verification_status"]), fmt.esc(r["editorial_status"]),
                          r["proposed"], "yes" if r["desc_ok"] else "no", "yes" if r["price_ok"] else "no"))
        return "\n".join(out)

    async def c_claims(self, owner, args):
        slug = self._slug(args)
        tool = await self.db.first("SELECT tool_id,name,official_website_url FROM tool WHERE slug=?", (slug,))
        if not tool:
            raise PubError("No tool with slug %s (see /pending)." % slug)
        rows = await self.db.all("SELECT claim_id,field_path,state,statement FROM claim WHERE tool_id=? ORDER BY field_path", (tool["tool_id"],))
        if not rows:
            return "%s has no claims." % tool["name"]
        out = ["📋 <b>%s</b> (%s)" % (fmt.esc(tool["name"]), fmt.esc(slug)),
               "Official site: " + fmt.link(tool["official_website_url"]), ""]
        for r in rows:
            icon = {"VERIFIED": "✅", "PROPOSED": "🟡", "UNKNOWN": "❔", "DISPUTED": "⚠️", "SUPERSEDED": "🗄"}.get(r["state"], "•")
            out.append("%s <code>%s</code> %s: %s" % (icon, fmt.esc(r["field_path"]), fmt.esc(r["state"]), fmt.esc(r["statement"][:220])))
        out += ["", "Check these against the official site, then /verify %s." % fmt.esc(slug)]
        return "\n".join(out)

    async def c_verify(self, owner, args):
        slug = self._slug(args)
        now = self.clock()
        tool = await self.db.first("SELECT tool_id,name FROM tool WHERE slug=?", (slug,))
        if not tool:
            raise PubError("No tool with slug %s (see /pending)." % slug)
        pending = await self.db.first("SELECT count(*) n FROM claim WHERE tool_id=? AND state='PROPOSED'", (tool["tool_id"],))
        if not pending or not pending["n"]:
            return "%s has no proposed claims left to verify. /approve_tool %s to show it in the library." % (tool["name"], slug)
        await self.db.batch([
            ("UPDATE claim SET state='VERIFIED', verified_at=?, verified_by=? WHERE tool_id=? AND state='PROPOSED'", (iso(now), str(owner), tool["tool_id"])),
            ("UPDATE tool SET verification_status='VERIFIED' WHERE tool_id=?", (tool["tool_id"],)),
            audit_sql("ADMIN", owner, "TOOL_VERIFIED", "tool", tool["tool_id"], None, now, claims=pending["n"]),
        ])
        return ("%s: %d claims marked VERIFIED by you. It becomes visible after /approve_tool %s."
                % (tool["name"], pending["n"], slug))

    async def c_approve_tool(self, owner, args):
        slug = self._slug(args)
        now = self.clock()
        tool = await self.db.first("SELECT tool_id,name,verification_status FROM tool WHERE slug=?", (slug,))
        if not tool:
            raise PubError("No tool with slug %s (see /pending)." % slug)
        if tool["verification_status"] != "VERIFIED":
            raise PubError("%s is not verified yet. /claims %s, then /verify %s." % (tool["name"], slug, slug))
        ok = await self.db.first(
            "SELECT (SELECT count(*) FROM claim WHERE tool_id=? AND state='VERIFIED' AND field_path LIKE 'description%') desc_ok, "
            "(SELECT count(*) FROM claim WHERE tool_id=? AND state='VERIFIED' AND (field_path LIKE 'pricing_details%' OR field_path='free_plan_available')) price_ok",
            (tool["tool_id"], tool["tool_id"]))
        if not ok["desc_ok"] or not ok["price_ok"]:
            raise PubError("%s is missing a verified %s claim; it would not be shown anyway." % (
                tool["name"], "description" if not ok["desc_ok"] else "pricing"))
        await self.db.batch([
            ("UPDATE tool SET editorial_status='APPROVED' WHERE tool_id=?", (tool["tool_id"],)),
            audit_sql("ADMIN", owner, "TOOL_APPROVED", "tool", tool["tool_id"], None, now),
        ])
        return ("%s is now APPROVED and shows in the library. This did not post it.\n"
                "To post it to a channel: /post %s public|premium, then /approve <post_id>. Sending is currently %s."
                % (tool["name"], slug, "ON" if self.cfg.pub_enabled else "OFF"))

    async def c_hide_tool(self, owner, args):
        slug = self._slug(args)
        now = self.clock()
        tool = await self.db.first("SELECT tool_id,name FROM tool WHERE slug=?", (slug,))
        if not tool:
            raise PubError("No tool with slug %s (see /pending)." % slug)
        await self.db.batch([
            ("UPDATE tool SET editorial_status='RESEARCHING' WHERE tool_id=?", (tool["tool_id"],)),
            audit_sql("ADMIN", owner, "TOOL_HIDDEN", "tool", tool["tool_id"], None, now),
        ])
        return "%s is hidden from the library again." % tool["name"]

    @staticmethod
    def _slug(args):
        s = args.strip()
        if not re.match(r"^[a-z0-9\-]{1,80}$", s):
            raise PubError("Give one tool slug, e.g. /verify chatgpt (see /pending).")
        return s

    @staticmethod
    def _slugkey(args):
        p = args.split()
        if len(p) != 2 or p[1] not in ("public", "premium") or not re.match(r"^[a-z0-9\-]{1,80}$", p[0]):
            raise PubError("Usage: <tool_slug> public|premium")
        return p[0], p[1]

    @staticmethod
    def _pid(args):
        if not args.strip().isdigit():
            raise PubError("Give a numeric post id (see /publog).")
        return int(args.strip())

    @staticmethod
    def _uid(s):
        s = (s or "").strip()
        if not s.isdigit() or not valid_user_id(int(s)):
            raise RefundError("Give a numeric Telegram user id.")
        return int(s)
