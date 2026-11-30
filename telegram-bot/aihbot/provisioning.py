"""Premium channel access. The backend entitlement is authoritative; Telegram membership is a consequence that is reconciled, not trusted.

Design (ADR 0014, Proposed): short-lived invite links that CREATE JOIN REQUESTS. The link alone admits nobody. When Telegram sends
a chat_join_request update the backend approves it only if the requester's verified Telegram user id is entitled and the link was
issued to that same user id. A forwarded link is therefore useless to anyone else. Removal is banChatMember then unbanChatMember
(only_if_banned), which removes a member without leaving a permanent ban."""
import datetime as dt, hashlib, logging, secrets, sqlite3
from . import audit
from .dbtx import tx
from .logsetup import event
from .membership import MembershipEntitlements, queue
from .telegram import TelegramError
from .timeutil import iso, utcnow

log = logging.getLogger("aihbot.provisioning")
MEMBER_STATUSES = ("member", "administrator", "creator", "restricted")


def link_ref(link):
    return hashlib.sha256(link.encode()).hexdigest()[:12]


def _is_inside(cm):
    if not isinstance(cm, dict):
        return False
    s = cm.get("status")
    return s in ("member", "administrator", "creator") or (s == "restricted" and cm.get("is_member") is True)


class ProvisioningService:
    def __init__(self, conn, client, premium, entitlements=None, clock=utcnow, admin_ids=()):
        self.c, self.client, self.cfg, self.clock = conn, client, premium, clock
        self.ent = entitlements or MembershipEntitlements(conn, clock)
        self.admin_ids = frozenset(admin_ids)

    def _open_rows(self, user_id):
        return self.c.execute("SELECT * FROM billing_access_provisioning WHERE user_id=? AND status IN ('LINK_ISSUED','JOINED') ORDER BY provisioning_id", (user_id,)).fetchall()

    # ---------- grant ----------
    def provision(self, user_id):
        """Gives an entitled user a way into the channel. Returns ('LINK', url) | ('ALREADY_MEMBER', None) | ('NOT_ENTITLED', None). Idempotent."""
        if not self.ent.has_premium(user_id):
            return "NOT_ENTITLED", None
        now = self.clock()
        for r in self._open_rows(user_id):
            if r["status"] == "JOINED":
                try:
                    if _is_inside(self.client.get_chat_member(self.cfg.channel_id, user_id)):
                        return "ALREADY_MEMBER", None
                except TelegramError as e:
                    if e.code is None or e.code >= 500:
                        raise
                self._mark(r["provisioning_id"], "REMOVED", note="user no longer in channel")
            elif r["status"] == "LINK_ISSUED" and r["link_expires_at"] > iso(now):
                return "LINK", r["invite_link"]                 # one live link per user: re-send it instead of minting another
            elif r["status"] == "LINK_ISSUED":
                self._revoke_link(r)
        m = self.c.execute("SELECT membership_id FROM billing_membership WHERE user_id=?", (user_id,)).fetchone()
        expire = now + dt.timedelta(minutes=self.cfg.invite_ttl_minutes)
        try:
            res = self.client.create_chat_invite_link(self.cfg.channel_id, "member-" + secrets.token_hex(4), expire.timestamp())
            link = res["invite_link"] if isinstance(res, dict) else None
            if not isinstance(link, str) or not link.startswith("https://t.me/"):
                raise TelegramError("unexpected invite link response", None)
        except TelegramError as e:
            with tx(self.c):
                self.c.execute("INSERT INTO billing_access_provisioning(user_id,membership_id,telegram_channel_id,status,created_at,last_error) VALUES(?,?,?,'FAILED',?,?)",
                               (user_id, m["membership_id"], str(self.cfg.channel_id), iso(now), f"telegram error code {e.code}"))
                audit.record(self.c, "SYSTEM", None, "PROVISIONING_FAILED", "membership", m["membership_id"], user_id, self.clock, code=e.code)
            raise
        with tx(self.c):
            self.c.execute("INSERT INTO billing_access_provisioning(user_id,membership_id,telegram_channel_id,invite_link,invite_link_reference,status,link_expires_at,created_at) VALUES(?,?,?,?,?,'LINK_ISSUED',?,?)",
                           (user_id, m["membership_id"], str(self.cfg.channel_id), link, link_ref(link), iso(expire), iso(now)))
            audit.record(self.c, "SYSTEM", None, "ACCESS_LINK_ISSUED", "membership", m["membership_id"], user_id, self.clock, ref=link_ref(link), expires_at=iso(expire))
        return "LINK", link

    def _mark(self, pid, status, note=None):
        with tx(self.c):
            self.c.execute("UPDATE billing_access_provisioning SET status=?, revoked_at=?, last_error=COALESCE(?, last_error) WHERE provisioning_id=?", (status, iso(self.clock()), note, pid))

    def _revoke_link(self, row):
        try:
            if row["invite_link"]:
                self.client.revoke_chat_invite_link(self.cfg.channel_id, row["invite_link"])
        except TelegramError:
            raise                       # a 4xx may mean missing rights, not an already revoked link
        self._mark(row["provisioning_id"], "REVOKED")

    # ---------- join requests ----------
    def handle_join_request(self, req):
        """Approve only when: right channel, a link we issued, issued to this user id, link still live, user still entitled. Returns the decision."""
        chat, frm, link = req.get("chat"), req.get("from"), (req.get("invite_link") or {}).get("invite_link")
        uid = frm.get("id") if isinstance(frm, dict) else None
        if not isinstance(chat, dict) or str(chat.get("id")) != str(self.cfg.channel_id) and ("@" + str(chat.get("username", ""))).lower() != str(self.cfg.channel_id).lower():
            return "IGNORED"
        decision, reason = "DECLINE", None
        row = self.c.execute("SELECT * FROM billing_access_provisioning WHERE invite_link=?", (link,)).fetchone() if isinstance(link, str) else None
        now = self.clock()
        if not isinstance(uid, int):
            reason = "bad_user"
        elif row is None:
            reason = "unknown_link"
        elif row["user_id"] != uid:
            reason = "link_issued_to_other_user"
        elif row["status"] != "LINK_ISSUED":
            reason = "link_" + row["status"].lower()
        elif row["link_expires_at"] <= iso(now):
            reason = "link_expired"
        elif not self.ent.has_premium(uid):
            reason = "not_entitled"
        else:
            decision = "APPROVE"
        if decision == "APPROVE":
            self.client.approve_chat_join_request(self.cfg.channel_id, uid)      # raises on API error: the request stays pending, the user can retry
            with tx(self.c):
                self.c.execute("UPDATE billing_access_provisioning SET status='JOINED', provisioned_at=? WHERE provisioning_id=?", (iso(now), row["provisioning_id"]))
                audit.record(self.c, "SYSTEM", None, "JOIN_APPROVED", "membership", row["membership_id"], uid, self.clock)
        else:
            try:
                if isinstance(uid, int):
                    self.client.decline_chat_join_request(self.cfg.channel_id, uid)
            except TelegramError:
                pass
            with tx(self.c):
                audit.record(self.c, "SYSTEM", None, "JOIN_DECLINED", "membership", None, uid if isinstance(uid, int) else None, self.clock, reason=reason)
        return decision

    def handle_member_update(self, upd):
        """chat_member updates: detect people who are inside without entitlement (for example added by a channel admin)."""
        chat, new = upd.get("chat"), upd.get("new_chat_member")
        if not isinstance(chat, dict) or str(chat.get("id")) != str(self.cfg.channel_id) or not isinstance(new, dict) or not _is_inside(new):
            return None
        user = new.get("user") or {}
        uid = user.get("id")
        if not isinstance(uid, int) or user.get("is_bot") or new.get("status") in ("administrator", "creator") or uid in self.admin_ids:
            return None
        if self.ent.has_premium(uid):
            return "OK"
        with tx(self.c):
            audit.record(self.c, "TELEGRAM", None, "UNENTITLED_JOIN", "channel", self.cfg.channel_id, uid, self.clock, note="member inside without a valid entitlement; run reconciliation with repair to remove")
        return "UNENTITLED"

    # ---------- removal ----------
    def revoke(self, user_id):
        """Removes access for a user who is no longer entitled. Skips (and says so) if the user became entitled again meanwhile."""
        if self.ent.has_premium(user_id):
            return "STILL_ENTITLED"
        for r in self.c.execute("SELECT * FROM billing_access_provisioning WHERE user_id=? AND status='LINK_ISSUED'", (user_id,)).fetchall():
            self._revoke_link(r)
        removed = False
        cm = self.client.get_chat_member(self.cfg.channel_id, user_id)
        if cm.get("status") == "kicked":
            self.client.unban_chat_member(self.cfg.channel_id, user_id)  # recover a crash after ban, before unban
        if _is_inside(cm):
            if cm.get("status") in ("administrator", "creator") or user_id in self.admin_ids:
                event(log, logging.WARNING, "not removing an administrator or owner", user_id=user_id)
            else:
                self.client.ban_chat_member(self.cfg.channel_id, user_id)
                self.client.unban_chat_member(self.cfg.channel_id, user_id)       # lifts the ban so a future paid renewal can rejoin
                removed = True
        with tx(self.c):
            self.c.execute("UPDATE billing_access_provisioning SET status='REMOVED', revoked_at=? WHERE user_id=? AND status='JOINED'", (iso(self.clock()), user_id))
            if removed:
                audit.record(self.c, "SYSTEM", None, "ACCESS_REMOVED", "channel", self.cfg.channel_id, user_id, self.clock)
        return "REMOVED" if removed else "NOT_INSIDE"

    # ---------- reconciliation ----------
    def reconcile(self, repair=False, limit=200):
        """Compares backend entitlement with actual channel membership via getChatMember. Findings are returned and audited.
        LIMIT: the Bot API cannot list all channel members, so only users the backend knows about (membership, provisioning, or an
        UNENTITLED_JOIN event seen through chat_member updates) can be checked. A silent unknown joiner is not detectable."""
        findings, checked = [], 0
        users = [r[0] for r in self.c.execute(
            "SELECT user_id FROM billing_membership UNION SELECT user_id FROM billing_access_provisioning UNION SELECT user_id FROM billing_audit_event WHERE event_type='UNENTITLED_JOIN' AND user_id IS NOT NULL LIMIT ?", (limit,))]
        for uid in users:
            checked += 1
            entitled = self.ent.has_premium(uid)
            try:
                inside = _is_inside(self.client.get_chat_member(self.cfg.channel_id, uid))
            except TelegramError as e:
                findings.append({"user_id": uid, "finding": "CHECK_FAILED", "code": e.code}); continue
            rows = self._open_rows(uid)
            live_link = any(r["status"] == "LINK_ISSUED" and r["link_expires_at"] > iso(self.clock()) for r in rows)
            if entitled and not inside and not live_link:
                findings.append({"user_id": uid, "finding": "ACTIVE_MEMBER_NOT_IN_CHANNEL"})
                if repair:
                    with tx(self.c):
                        queue(self.c, "PROVISION", uid, f"recon-prov:{uid}:{iso(self.clock())}", {}, self.clock)
            elif entitled and inside and not any(r["status"] == "JOINED" for r in rows):
                with tx(self.c):
                    m = self.c.execute("SELECT membership_id FROM billing_membership WHERE user_id=?", (uid,)).fetchone()
                    if m:
                        self.c.execute("INSERT INTO billing_access_provisioning(user_id,membership_id,telegram_channel_id,status,created_at,provisioned_at) VALUES(?,?,?,'JOINED',?,?)",
                                       (uid, m["membership_id"], str(self.cfg.channel_id), iso(self.clock()), iso(self.clock())))
                findings.append({"user_id": uid, "finding": "STATE_UPDATED_JOINED_NOT_RECORDED"})
            elif not entitled and inside and uid not in self.admin_ids:
                m = self.c.execute("SELECT status FROM billing_membership WHERE user_id=?", (uid,)).fetchone()
                kind = {"EXPIRED": "EXPIRED_MEMBER_STILL_INSIDE", "REFUNDED": "REFUNDED_MEMBER_STILL_INSIDE"}.get(m["status"] if m else None, "USER_JOINED_WITHOUT_ENTITLEMENT")
                findings.append({"user_id": uid, "finding": kind})
                if repair:
                    with tx(self.c):
                        queue(self.c, "REVOKE", uid, f"recon-revoke:{uid}:{iso(self.clock())}", {}, self.clock)
        with tx(self.c):
            for f in findings:
                audit.record(self.c, "SYSTEM", None, "RECONCILIATION_FINDING", "channel", self.cfg.channel_id, f["user_id"], self.clock, finding=f["finding"], repair=repair)
        return {"checked": checked, "findings": findings, "repair": repair}

    def check_bot_rights(self, bot_id):
        """Startup check (live Telegram, NOT VERIFIED in Phase 5 tests): the bot must be an admin that can invite and restrict."""
        cm = self.client.get_chat_member(self.cfg.channel_id, bot_id)
        return cm.get("status") == "administrator" and bool(cm.get("can_invite_users")) and bool(cm.get("can_restrict_members"))
