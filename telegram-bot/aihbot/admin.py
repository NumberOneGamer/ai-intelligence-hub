"""Service-level admin operations (Phase 7 will expose these through a dashboard; no UI exists in Phase 5).
Every method checks that the actor's Telegram user id is in AIH_ADMIN_USER_IDS. A refused call is audited and raises PermissionError.
Every mutating call is audited with the acting admin id."""
import json, sqlite3
from . import audit
from .dbtx import tx
from .membership import MembershipError
from .provisioning import link_ref
from .refunds import RefundError
from .timeutil import iso, utcnow
from .users import valid_user_id


def _d(row):
    return dict(row) if row is not None else None


class AdminService:
    def __init__(self, conn, admin_ids, memberships, refunds, provisioning=None, clock=utcnow):
        self.c, self.admins, self.m, self.r, self.prov, self.clock = conn, frozenset(admin_ids), memberships, refunds, provisioning, clock

    def _auth(self, actor_id, action):
        if isinstance(actor_id, bool) or not isinstance(actor_id, int) or actor_id not in self.admins:
            try:
                with tx(self.c):
                    audit.record(self.c, "USER", actor_id, "UNAUTHORIZED_ADMIN_ACTION", "admin", None, actor_id if valid_user_id(actor_id) else None, self.clock, action=action)
            except sqlite3.Error:
                pass
            raise PermissionError("not authorised")

    # ---- inspect ----
    def payments(self, actor_id, user_id=None, status=None, limit=50):
        self._auth(actor_id, "payments")
        q, a = "SELECT payment_id,internal_reference,user_id,plan_id,total_amount,currency,status,telegram_charge_id,payer_user_id,created_at,paid_at FROM billing_payment WHERE 1=1", []
        if user_id is not None: q += " AND user_id=?"; a.append(user_id)
        if status is not None: q += " AND status=?"; a.append(status)
        return [dict(r) for r in self.c.execute(q + " ORDER BY payment_id DESC LIMIT ?", (*a, min(limit, 200)))]

    def memberships(self, actor_id, user_id=None, status=None, limit=50):
        self._auth(actor_id, "memberships")
        q, a = "SELECT m.*, e.status entitlement_status FROM billing_membership m LEFT JOIN billing_entitlement e ON e.user_id=m.user_id WHERE 1=1", []
        if user_id is not None: q += " AND m.user_id=?"; a.append(user_id)
        if status is not None: q += " AND m.status=?"; a.append(status)
        return [dict(r) for r in self.c.execute(q + " ORDER BY m.membership_id DESC LIMIT ?", (*a, min(limit, 200)))]

    def search_user(self, actor_id, user_id):
        """Everything about one Telegram user id."""
        self._auth(actor_id, "search_user")
        return {"membership": _d(self.m.get(user_id)), "view": self.m.view(user_id),
                "payments": [dict(r) for r in self.c.execute("SELECT payment_id,internal_reference,total_amount,status,telegram_charge_id,created_at,paid_at FROM billing_payment WHERE user_id=? ORDER BY payment_id DESC", (user_id,))],
                "refunds": [dict(r) for r in self.c.execute("SELECT r.* FROM billing_refund r JOIN billing_payment p ON p.payment_id=r.payment_id WHERE p.user_id=? ORDER BY refund_id DESC", (user_id,))],
                "provisioning": self._prov_rows(user_id)}

    def _prov_rows(self, user_id=None, failed_only=False):
        q = "SELECT provisioning_id,user_id,membership_id,status,invite_link_reference,link_expires_at,created_at,provisioned_at,revoked_at,last_error FROM billing_access_provisioning WHERE 1=1"
        a = []
        if user_id is not None: q += " AND user_id=?"; a.append(user_id)
        if failed_only: q += " AND status='FAILED'"
        return [dict(r) for r in self.c.execute(q + " ORDER BY provisioning_id DESC LIMIT 100", a)]   # the invite link itself is never returned

    def failed_events(self, actor_id, limit=100):
        """Failed payment processing and other problem events."""
        self._auth(actor_id, "failed_events")
        ph = ",".join("?" * len(audit.FAILURE_EVENTS))
        return [dict(r) for r in self.c.execute(f"SELECT * FROM billing_audit_event WHERE event_type IN ({ph}) ORDER BY audit_id DESC LIMIT ?", (*audit.FAILURE_EVENTS, min(limit, 500)))]

    def payments_needing_review(self, actor_id):
        self._auth(actor_id, "payments_needing_review")
        return [dict(r) for r in self.c.execute("SELECT * FROM billing_payment WHERE status='REVIEW' ORDER BY payment_id")]

    def refund_queue(self, actor_id, status=None):
        self._auth(actor_id, "refund_queue")
        q = "SELECT * FROM billing_refund" + (" WHERE status=?" if status else " WHERE status IN ('REQUESTED','UNDER_REVIEW','APPROVED','PROCESSING','FAILED')")
        return [dict(r) for r in self.c.execute(q + " ORDER BY refund_id", (status,) if status else ())]

    def provisioning_failures(self, actor_id):
        self._auth(actor_id, "provisioning_failures")
        return {"provisioning": self._prov_rows(failed_only=True),
                "outbox": [dict(r) for r in self.c.execute("SELECT outbox_id,kind,user_id,status,attempts,last_error,updated_at FROM billing_outbox WHERE status='FAILED' OR (status='PENDING' AND attempts>0) ORDER BY outbox_id")]}

    def expiring(self, actor_id, within_days=7):
        self._auth(actor_id, "expiring")
        import datetime as dt
        limit = iso(self.clock() + dt.timedelta(days=within_days))
        return [dict(r) for r in self.c.execute("SELECT user_id,status,expires_at FROM billing_membership WHERE status IN ('ACTIVE','EXPIRING_SOON','CANCELLED') AND expires_at<=? ORDER BY expires_at", (limit,))]

    def audit_history(self, actor_id, user_id=None, entity_type=None, entity_id=None, limit=100):
        self._auth(actor_id, "audit_history")
        q, a = "SELECT * FROM billing_audit_event WHERE 1=1", []
        if user_id is not None: q += " AND user_id=?"; a.append(user_id)
        if entity_type: q += " AND entity_type=?"; a.append(entity_type)
        if entity_id is not None: q += " AND entity_id=?"; a.append(str(entity_id))
        return [dict(r) for r in self.c.execute(q + " ORDER BY audit_id DESC LIMIT ?", (*a, min(limit, 500)))]

    # ---- change (all audited with the admin id) ----
    def grant(self, actor_id, user_id, days, reason):
        self._auth(actor_id, "grant")
        if not valid_user_id(user_id) or isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 366 or not str(reason or "").strip():
            raise ValueError("grant needs a valid user id, 1-366 days and a reason")
        return self.m.grant(actor_id, user_id, days, str(reason)[:300])

    def suspend(self, actor_id, user_id, reason):
        self._auth(actor_id, "suspend")
        if not str(reason or "").strip():
            raise ValueError("a reason is required")
        return self.m.suspend(actor_id, user_id, str(reason)[:300])

    def reinstate(self, actor_id, user_id, reason):
        self._auth(actor_id, "reinstate")
        return self.m.reinstate(actor_id, user_id, str(reason or "")[:300])

    def refund_start_review(self, actor_id, refund_id):
        self._auth(actor_id, "refund_start_review"); return self.r.review_step(actor_id, refund_id, "UNDER_REVIEW")

    def refund_approve(self, actor_id, refund_id, note=""):
        self._auth(actor_id, "refund_approve"); return self.r.review_step(actor_id, refund_id, "APPROVED", note)

    def refund_reject(self, actor_id, refund_id, note=""):
        self._auth(actor_id, "refund_reject"); return self.r.review_step(actor_id, refund_id, "REJECTED", note)

    def refund_process(self, actor_id, refund_id):
        self._auth(actor_id, "refund_process"); return self.r.process(actor_id, refund_id)

    def refund_open_for_payment(self, actor_id, payment_id, reason):
        """An admin opens a refund request on behalf of a user (for example a payment in REVIEW)."""
        self._auth(actor_id, "refund_open")
        return self.r.request(actor_id, payment_id, reason, actor_type="ADMIN")

    def reconcile(self, actor_id, repair=False):
        self._auth(actor_id, "reconcile")
        if self.prov is None:
            raise RuntimeError("provisioning not configured")
        return self.prov.reconcile(repair=repair)

    def retry_failed_outbox(self, actor_id, outbox_id):
        self._auth(actor_id, "retry_outbox")
        with tx(self.c):
            cur = self.c.execute("UPDATE billing_outbox SET status='PENDING', attempts=0, next_attempt_at=?, updated_at=? WHERE outbox_id=? AND status='FAILED'", (iso(self.clock()), iso(self.clock()), outbox_id))
            if cur.rowcount:
                audit.record(self.c, "ADMIN", actor_id, "OUTBOX_RETRY_REQUESTED", "outbox", outbox_id, None, self.clock)
        return bool(cur.rowcount)
