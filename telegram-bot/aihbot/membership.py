"""Membership and entitlement engine. The backend is the single source of truth.

States and meaning
  INACTIVE         no paid period yet, no checkout started
  PENDING_PAYMENT  first checkout started, nothing paid yet (only used before the first paid period)
  ACTIVE           paid period running, entitled
  EXPIRING_SOON    paid period running and ends within the warning window, entitled
  CANCELLED        user cancelled: nothing renews, still entitled until expires_at
  EXPIRED          paid period ended, not entitled
  REFUNDED         refund completed and no paid time remains, not entitled
  SUSPENDED        an admin withdrew access, not entitled (reversible by an admin)
Entitled means: status in ACTIVE/EXPIRING_SOON/CANCELLED AND expires_at is in the future. That time check runs on every read,
so a late expiration job can never leave someone entitled. Time is UTC from the server clock only."""
import datetime as dt, json
from . import audit
from .access import EntitlementProvider
from .dbtx import tx
from .timeutil import add_days, iso, parse, utcnow

STATES = ("INACTIVE", "PENDING_PAYMENT", "ACTIVE", "EXPIRING_SOON", "EXPIRED", "CANCELLED", "REFUNDED", "SUSPENDED")
ENTITLED_STATES = ("ACTIVE", "EXPIRING_SOON", "CANCELLED")
TRANSITIONS = {
    "INACTIVE": {"PENDING_PAYMENT", "ACTIVE", "SUSPENDED"},
    "PENDING_PAYMENT": {"ACTIVE", "INACTIVE", "SUSPENDED"},
    "ACTIVE": {"ACTIVE", "EXPIRING_SOON", "EXPIRED", "CANCELLED", "REFUNDED", "SUSPENDED"},
    "EXPIRING_SOON": {"ACTIVE", "EXPIRED", "CANCELLED", "REFUNDED", "SUSPENDED"},
    "CANCELLED": {"ACTIVE", "EXPIRED", "REFUNDED", "SUSPENDED"},
    "EXPIRED": {"ACTIVE", "REFUNDED", "SUSPENDED"},
    "REFUNDED": {"ACTIVE", "SUSPENDED"},
    "SUSPENDED": {"ACTIVE", "EXPIRED", "REFUNDED", "INACTIVE"},
}


class MembershipError(Exception):
    pass


def check_transition(old, new):
    if new not in TRANSITIONS.get(old, ()):
        raise MembershipError(f"illegal membership transition {old} -> {new}")


def is_entitled(status, expires_at, now):
    return status in ENTITLED_STATES and bool(expires_at) and expires_at > iso(now)


def sync_entitlement(conn, user_id, now, clock=utcnow):
    """Makes the entitlement row match the membership row. Runs inside the caller's transaction. Returns True when the user is entitled."""
    m = conn.execute("SELECT * FROM billing_membership WHERE user_id=?", (user_id,)).fetchone()
    ent = conn.execute("SELECT * FROM billing_entitlement WHERE user_id=? AND entitlement_type='PREMIUM'", (user_id,)).fetchone()
    if m is None:
        return False
    entitled = is_entitled(m["status"], m["expires_at"], now)
    t = iso(now)
    if entitled:
        if ent is None:
            conn.execute("INSERT INTO billing_entitlement(user_id,entitlement_type,status,granted_at,expires_at) VALUES(?, 'PREMIUM','ACTIVE',?,?)", (user_id, t, m["expires_at"]))
        elif ent["status"] != "ACTIVE":
            conn.execute("UPDATE billing_entitlement SET status='ACTIVE', granted_at=?, expires_at=?, revoked_at=NULL WHERE entitlement_id=?", (t, m["expires_at"], ent["entitlement_id"]))
        else:
            conn.execute("UPDATE billing_entitlement SET expires_at=? WHERE entitlement_id=?", (m["expires_at"], ent["entitlement_id"]))
    elif ent is not None and ent["status"] == "ACTIVE":
        new = "EXPIRED" if m["status"] == "EXPIRED" else "REVOKED"
        conn.execute("UPDATE billing_entitlement SET status=?, revoked_at=? WHERE entitlement_id=?", (new, t, ent["entitlement_id"]))
    return entitled


def queue(conn, kind, user_id, dedupe_key, payload=None, clock=utcnow):
    """Adds an outbox job inside the caller's transaction. Duplicate keys are ignored, so retries never double-send."""
    t = iso(clock())
    cur = conn.execute("INSERT OR IGNORE INTO billing_outbox(dedupe_key,kind,user_id,payload_json,next_attempt_at,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                       (dedupe_key, kind, user_id, json.dumps(payload or {}), t, t, t))
    return cur.rowcount == 1


def _set_status(conn, m, new, now, **extra):
    check_transition(m["status"], new)
    sets = {"status": new, "updated_at": iso(now)}
    sets.update(extra)
    conn.execute(f"UPDATE billing_membership SET {', '.join(k + '=?' for k in sets)} WHERE membership_id=?", (*sets.values(), m["membership_id"]))


def apply_paid_period(conn, user_id, plan_id, duration_days, now, source="PAYMENT", clock=utcnow):
    """Creates or extends the membership for one VERIFIED paid (or admin granted) period. Caller holds the transaction.
    Renewal before expiry extends from the existing expiry; after expiry it restarts from `now`. Returns (membership_row, kind)."""
    m = conn.execute("SELECT * FROM billing_membership WHERE user_id=?", (user_id,)).fetchone()
    t = iso(now)
    if m is None:
        conn.execute("INSERT INTO billing_membership(user_id,plan_id,status,source,starts_at,expires_at,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                     (user_id, plan_id, "ACTIVE", source, t, iso(add_days(now, duration_days)), t, t))
        kind = "ACTIVATED"
    elif m["status"] == "SUSPENDED":
        base = parse(m["expires_at"]) if m["expires_at"] and m["expires_at"] > t else now      # time is kept, entitlement stays withdrawn
        conn.execute("UPDATE billing_membership SET expires_at=?, updated_at=? WHERE membership_id=?", (iso(add_days(base, duration_days)), t, m["membership_id"]))
        kind = "EXTENDED_WHILE_SUSPENDED"
    elif m["status"] in ENTITLED_STATES and m["expires_at"] and m["expires_at"] > t:
        _set_status(conn, m, "ACTIVE", now, plan_id=plan_id, source=source, expires_at=iso(add_days(parse(m["expires_at"]), duration_days)), cancelled_at=None)
        kind = "RENEWED"
    else:
        _set_status(conn, m, "ACTIVE", now, plan_id=plan_id, source=source, starts_at=t, expires_at=iso(add_days(now, duration_days)), cancelled_at=None)
        kind = "ACTIVATED"
    sync_entitlement(conn, user_id, now, clock)
    return conn.execute("SELECT * FROM billing_membership WHERE user_id=?", (user_id,)).fetchone(), kind


class MembershipEntitlements(EntitlementProvider):
    """The real Phase 5 provider behind AccessPolicy (ADR 0010). Reads the entitlement row and re-checks the clock on every call."""
    def __init__(self, conn, clock=utcnow):
        self.c, self.clock = conn, clock

    def has_premium(self, user_id):
        r = self.c.execute("SELECT e.status es, e.expires_at ee, m.status ms, m.expires_at me FROM billing_entitlement e JOIN billing_membership m ON m.user_id=e.user_id "
                           "WHERE e.user_id=? AND e.entitlement_type='PREMIUM'", (user_id,)).fetchone()
        if r is None or r["es"] != "ACTIVE":
            return False
        now = self.clock()
        return is_entitled(r["ms"], r["me"], now) and r["ee"] > iso(now)


class MembershipService:
    def __init__(self, conn, premium, clock=utcnow, admin_ids=()):
        self.c, self.cfg, self.clock = conn, premium, clock
        self.admin_ids = frozenset(admin_ids)

    def _admin(self, actor):
        if isinstance(actor, bool) or actor not in self.admin_ids:
            raise PermissionError("not authorised")

    # ---- reads ----
    def get(self, user_id):
        return self.c.execute("SELECT * FROM billing_membership WHERE user_id=?", (user_id,)).fetchone()

    def view(self, user_id):
        """What the user may see. The effective state is computed from the clock, so it is right even if the expiration job is late."""
        m, now = self.get(user_id), self.clock()
        if m is None:
            return {"state": "INACTIVE", "entitled": False, "expires_at": None, "starts_at": None, "plan_id": None}
        state = m["status"]
        if state in ENTITLED_STATES and not is_entitled(state, m["expires_at"], now):
            state = "EXPIRED"
        elif state == "ACTIVE" and parse(m["expires_at"]) - now <= dt.timedelta(days=self.cfg.expiry_warning_days):
            state = "EXPIRING_SOON"
        return {"state": state, "entitled": is_entitled(m["status"], m["expires_at"], now), "expires_at": m["expires_at"], "starts_at": m["starts_at"],
                "plan_id": m["plan_id"], "cancelled_at": m["cancelled_at"], "source": m["source"]}

    # ---- user actions ----
    def cancel(self, user_id):
        """Cancellation never refunds and never shortens the paid period: it only stops expiry reminders. Nothing renews automatically anyway."""
        now = self.clock()
        with tx(self.c):
            m = self.get(user_id)
            if m is None or not is_entitled(m["status"], m["expires_at"], now) or m["status"] == "CANCELLED":
                return False
            _set_status(self.c, m, "CANCELLED", now, cancelled_at=iso(now))
            audit.record(self.c, "USER", user_id, "MEMBERSHIP_CANCELLED", "membership", m["membership_id"], user_id, self.clock, expires_at=m["expires_at"])
        return True

    # ---- admin level operations (authorisation is enforced in admin.py) ----
    def grant(self, actor_id, user_id, days, reason):
        self._admin(actor_id)
        now = self.clock()
        plan = self.c.execute("SELECT plan_id FROM billing_plan WHERE is_active=1").fetchone()
        if plan is None:
            raise MembershipError("no active plan")
        with tx(self.c):
            m, kind = apply_paid_period(self.c, user_id, plan["plan_id"], days, now, "ADMIN_GRANT", self.clock)
            audit.record(self.c, "ADMIN", actor_id, "MEMBERSHIP_GRANTED", "membership", m["membership_id"], user_id, self.clock, days=days, reason=reason, kind=kind, expires_at=m["expires_at"])
            queue(self.c, "NOTIFY", user_id, f"grant-note:{m['membership_id']}:{m['expires_at']}", {"text": "Your premium membership is active. Open /membership to get your channel access link."}, self.clock)
            queue(self.c, "PROVISION", user_id, f"grant-prov:{m['membership_id']}:{m['expires_at']}", {}, self.clock)
        return self.view(user_id)

    def suspend(self, actor_id, user_id, reason):
        self._admin(actor_id)
        now = self.clock()
        with tx(self.c):
            m = self.get(user_id)
            if m is None:
                raise MembershipError("no membership")
            if m["status"] != "SUSPENDED":
                _set_status(self.c, m, "SUSPENDED", now)
                sync_entitlement(self.c, user_id, now, self.clock)
                audit.record(self.c, "ADMIN", actor_id, "MEMBERSHIP_SUSPENDED", "membership", m["membership_id"], user_id, self.clock, reason=reason)
                queue(self.c, "REVOKE", user_id, f"revoke:{m['membership_id']}:suspend:{iso(now)}", {}, self.clock)
        return self.view(user_id)

    def reinstate(self, actor_id, user_id, reason):
        self._admin(actor_id)
        now = self.clock()
        with tx(self.c):
            m = self.get(user_id)
            if m is None or m["status"] != "SUSPENDED":
                raise MembershipError("membership is not suspended")
            live = bool(m["expires_at"]) and m["expires_at"] > iso(now)
            _set_status(self.c, m, "ACTIVE" if live else "EXPIRED", now)
            sync_entitlement(self.c, user_id, now, self.clock)
            audit.record(self.c, "ADMIN", actor_id, "MEMBERSHIP_REINSTATED", "membership", m["membership_id"], user_id, self.clock, reason=reason, live=live)
            if live:
                queue(self.c, "PROVISION", user_id, f"reinstate-prov:{m['membership_id']}:{iso(now)}", {}, self.clock)
        return self.view(user_id)

    # ---- expiration processing (safe to run any number of times) ----
    def run_expiration(self):
        now = self.clock()
        t = iso(now)
        stats = {"expired": 0, "expiring_soon": 0, "pending_reset": 0}
        warn_until = iso(add_days(now, self.cfg.expiry_warning_days))
        with tx(self.c):
            rows = self.c.execute("SELECT * FROM billing_membership WHERE status IN ('ACTIVE','EXPIRING_SOON','CANCELLED') AND expires_at <= ?", (t,)).fetchall()
            for m in rows:
                _set_status(self.c, m, "EXPIRED", now)
                sync_entitlement(self.c, m["user_id"], now, self.clock)
                audit.record(self.c, "SYSTEM", None, "MEMBERSHIP_EXPIRED", "membership", m["membership_id"], m["user_id"], self.clock, expired_at=m["expires_at"])
                queue(self.c, "REVOKE", m["user_id"], f"revoke:{m['membership_id']}:expired:{m['expires_at']}", {}, self.clock)
                queue(self.c, "NOTIFY", m["user_id"], f"expired-note:{m['membership_id']}:{m['expires_at']}",
                      {"text": "Your premium membership has ended and channel access removal is queued. You can renew any time from /membership."}, self.clock)
                stats["expired"] += 1
            soon = self.c.execute("SELECT * FROM billing_membership WHERE status='ACTIVE' AND expires_at > ? AND expires_at <= ?", (t, warn_until)).fetchall()
            for m in soon:
                _set_status(self.c, m, "EXPIRING_SOON", now)
                audit.record(self.c, "SYSTEM", None, "MEMBERSHIP_EXPIRING_SOON", "membership", m["membership_id"], m["user_id"], self.clock, expires_at=m["expires_at"])
                queue(self.c, "NOTIFY", m["user_id"], f"warn-note:{m['membership_id']}:{m['expires_at']}",
                      {"text": f"Your premium membership ends on {m['expires_at'][:10]} (UTC). Nothing renews automatically. To keep access, renew from /membership."}, self.clock)
                stats["expiring_soon"] += 1
            # a renewal that pushed expiry past the warning window moves EXPIRING_SOON back
            for m in self.c.execute("SELECT * FROM billing_membership WHERE status='EXPIRING_SOON' AND expires_at > ?", (warn_until,)).fetchall():
                _set_status(self.c, m, "ACTIVE", now)
            # a first checkout that never completed
            for m in self.c.execute("SELECT m.* FROM billing_membership m WHERE m.status='PENDING_PAYMENT' AND NOT EXISTS "
                                    "(SELECT 1 FROM billing_payment p WHERE p.user_id=m.user_id AND p.status='PENDING' AND p.expires_at > ?)", (t,)).fetchall():
                _set_status(self.c, m, "INACTIVE", now)
                stats["pending_reset"] += 1
        return stats
