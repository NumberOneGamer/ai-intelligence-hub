"""Refund workflow. Nothing is refunded automatically and nothing is called completed until Telegram's refundStarPayment returns true.
Official method: https://core.telegram.org/bots/api (refundStarPayment: user_id, telegram_payment_charge_id; returns True on success).
No refund policy is approved yet (deferred decision), so processing is disabled by default (AIH_REFUND_PROCESSING_ENABLED)."""
import datetime as dt, logging, sqlite3
from . import audit
from .dbtx import tx
from .membership import MembershipError, _set_status, queue, sync_entitlement
from .telegram import TelegramError
from .timeutil import iso, parse, utcnow

log = logging.getLogger("aihbot.refunds")
STATES = ("REQUESTED", "UNDER_REVIEW", "APPROVED", "REJECTED", "PROCESSING", "COMPLETED", "FAILED")
TRANSITIONS = {"REQUESTED": {"UNDER_REVIEW", "REJECTED"}, "UNDER_REVIEW": {"APPROVED", "REJECTED"}, "APPROVED": {"PROCESSING"},
               "PROCESSING": {"COMPLETED", "FAILED"}, "FAILED": {"PROCESSING"}, "REJECTED": set(), "COMPLETED": set()}
REFUNDABLE_PAYMENT = ("PAID", "REVIEW")


class RefundError(Exception):
    pass


class RefundService:
    def __init__(self, conn, client=None, clock=utcnow, processing_enabled=False, admin_ids=(), entitlement_policy=None):
        self.c, self.client, self.clock, self.enabled = conn, client, clock, processing_enabled
        self.admin_ids = frozenset(admin_ids)
        self.entitlement_policy = entitlement_policy

    def _admin(self, actor):
        if isinstance(actor, bool) or actor not in self.admin_ids:
            raise PermissionError("not authorised")

    def _move(self, r, new):
        if new not in TRANSITIONS[r["status"]]:
            raise RefundError(f"illegal refund transition {r['status']} -> {new}")

    def get(self, refund_id):
        return self.c.execute("SELECT * FROM billing_refund WHERE refund_id=?", (refund_id,)).fetchone()

    def request(self, requested_by, payment_id, reason, actor_type="USER"):
        """A user may request a refund only for their own payment. A duplicate request is refused by a unique index."""
        if actor_type != "USER":
            self._admin(requested_by)
        now = self.clock()
        with tx(self.c):
            p = self.c.execute("SELECT * FROM billing_payment WHERE payment_id=?", (payment_id,)).fetchone()
            if p is None or p["status"] not in REFUNDABLE_PAYMENT or not p["telegram_charge_id"]:
                raise RefundError("This payment cannot be refunded.")
            if actor_type == "USER" and requested_by not in (p["user_id"], p["payer_user_id"]):
                raise RefundError("This payment cannot be refunded.")
            try:
                cur = self.c.execute("INSERT INTO billing_refund(payment_id,requested_by,reason,status,telegram_charge_id,requested_at,updated_at) VALUES(?,?,?,'REQUESTED',?,?,?)",
                                     (payment_id, requested_by, (reason or "")[:500], p["telegram_charge_id"], iso(now), iso(now)))
            except sqlite3.IntegrityError:
                raise RefundError("A refund request for this payment already exists.") from None
            audit.record(self.c, actor_type, requested_by, "REFUND_REQUESTED", "refund", cur.lastrowid, p["user_id"], self.clock, payment_id=payment_id)
            return cur.lastrowid

    def review_step(self, admin_id, refund_id, new, note=""):
        """UNDER_REVIEW, APPROVED or REJECTED. The deciding admin is recorded."""
        self._admin(admin_id)
        with tx(self.c):
            r = self.get(refund_id)
            if r is None:
                raise RefundError("unknown refund")
            self._move(r, new)
            self.c.execute("UPDATE billing_refund SET status=?, processed_by=?, updated_at=?, last_error=COALESCE(?, last_error) WHERE refund_id=?",
                           (new, admin_id, iso(self.clock()), note[:300] or None, refund_id))
            p = self.c.execute("SELECT user_id FROM billing_payment WHERE payment_id=?", (r["payment_id"],)).fetchone()
            audit.record(self.c, "ADMIN", admin_id, "REFUND_" + new, "refund", refund_id, p["user_id"], self.clock, note=note)
            if new == "REJECTED":
                queue(self.c, "NOTIFY", r["requested_by"], f"refund-rejected:{refund_id}", {"text": "Your refund request was reviewed and not approved. For questions use /paysupport."}, self.clock)
        return self.get(refund_id)

    def process(self, admin_id, refund_id):
        """Calls Telegram. COMPLETED only when Telegram returns True. A network error leaves the refund PROCESSING (outcome unknown), never COMPLETED."""
        self._admin(admin_id)
        if self.entitlement_policy is None:
            raise RefundError("Refund entitlement policy has not been approved or supplied.")
        if not self.enabled:
            raise RefundError("Refund processing is disabled: no refund policy has been approved by the owner.")
        if self.client is None:
            raise RefundError("no Telegram client")
        with tx(self.c):
            r = self.get(refund_id)
            if r is None:
                raise RefundError("unknown refund")
            if r["status"] == "PROCESSING":
                raise RefundError("Refund outcome is unresolved. Reconcile Telegram evidence before further action; no blind retry is permitted.")
            self._move(r, "PROCESSING")
            p = self.c.execute("SELECT * FROM billing_payment WHERE payment_id=?", (r["payment_id"],)).fetchone()
            if p["status"] not in REFUNDABLE_PAYMENT:
                raise RefundError("payment is not refundable")
            self.c.execute("UPDATE billing_refund SET status='PROCESSING', processed_by=?, updated_at=? WHERE refund_id=?", (admin_id, iso(self.clock()), refund_id))
            audit.record(self.c, "ADMIN", admin_id, "REFUND_PROCESSING", "refund", refund_id, p["user_id"], self.clock)
        payer = p["payer_user_id"] or p["user_id"]
        try:
            ok = self.client.refund_star_payment(payer, r["telegram_charge_id"])
        except TelegramError as e:
            if e.code is None or e.code >= 500:          # outcome unknown: do not retry blindly and do not claim completion
                with tx(self.c):
                    audit.record(self.c, "SYSTEM", None, "REFUND_OUTCOME_UNKNOWN", "refund", refund_id, p["user_id"], self.clock, error=f"telegram error code {e.code}")
                return self.get(refund_id)
            self._fail(refund_id, p["user_id"], f"telegram error code {e.code}")
            return self.get(refund_id)
        if ok is not True:
            self._fail(refund_id, p["user_id"], "telegram did not confirm the refund")
            return self.get(refund_id)
        self._complete(r, p)
        return self.get(refund_id)

    def _fail(self, refund_id, user_id, err):
        with tx(self.c):
            self.c.execute("UPDATE billing_refund SET status='FAILED', last_error=?, updated_at=? WHERE refund_id=? AND status='PROCESSING'", (err[:300], iso(self.clock()), refund_id))
            audit.record(self.c, "SYSTEM", None, "REFUND_FAILED", "refund", refund_id, user_id, self.clock, error=err[:200])

    def _complete(self, r, p):
        now = self.clock()
        with tx(self.c):
            self.c.execute("UPDATE billing_refund SET status='COMPLETED', completed_at=?, updated_at=?, last_error=NULL WHERE refund_id=? AND status='PROCESSING'", (iso(now), iso(now), r["refund_id"]))
            self.c.execute("UPDATE billing_payment SET status='REFUNDED', updated_at=? WHERE payment_id=? AND status IN ('PAID','REVIEW')", (iso(now), p["payment_id"]))
            # No default refund consequence. Caller must supply an explicitly approved policy.
            # Policy runs in the same transaction, updating entitlement and queuing revocation as needed.
            effect = self.entitlement_policy(self.c, p, now, self.clock)
            audit.record(self.c, "SYSTEM", None, "REFUND_COMPLETED", "refund", r["refund_id"], p["user_id"], self.clock, payment_id=p["payment_id"], membership_effect=effect)
            queue(self.c, "NOTIFY", r["requested_by"], f"refund-done:{r['refund_id']}", {"text": "Your refund was processed by Telegram. Stars appear in your Telegram balance. Related premium access has been updated."}, self.clock)
