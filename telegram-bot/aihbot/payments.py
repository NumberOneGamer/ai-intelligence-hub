"""Stars payment lifecycle: invoice record, pre-checkout validation, successful payment verification.

Rule that everything here enforces: Premium is granted ONLY by process_successful_payment, and only after the update is validated
against the pending payment record that the backend created BEFORE the invoice was sent. A payment attempt, a pre-checkout answer,
a callback, a username or any user supplied reference never grants anything."""
import datetime as dt, enum, logging, re, secrets, sqlite3
from . import audit
from .dbtx import tx
from .membership import MembershipError, apply_paid_period, queue
from .timeutil import add_days, iso, utcnow
from .users import valid_user_id
from .logsetup import event

log = logging.getLogger("aihbot.payments")
PAYLOAD_RE = re.compile(r"^[A-Za-z0-9_\-]{16,128}$")
CURRENCY = "XTR"          # Telegram Stars, per https://core.telegram.org/bots/payments-stars


class BillingUnavailable(Exception):
    """No active plan, or the user may not buy right now. The message is safe to show."""


class Outcome(enum.Enum):
    ACTIVATED = "ACTIVATED"
    RENEWED = "RENEWED"
    DUPLICATE = "DUPLICATE"            # the same successful payment was delivered again: no effect
    REVIEW = "REVIEW"                  # money moved but the update did not match our record: no Premium, an admin must look
    UNMATCHED = "UNMATCHED"            # no payment record at all: no Premium
    INVALID = "INVALID"                # malformed update


class PaymentService:
    def __init__(self, conn, clock=utcnow, invoice_ttl_minutes=60):
        self.c, self.clock, self.ttl = conn, clock, invoice_ttl_minutes

    # ---------- 4.1 invoice ----------
    def start_checkout(self, user_id):
        """Stores the PENDING payment first, then returns it. The caller sends the invoice afterwards. Reuses a live pending invoice."""
        if not valid_user_id(user_id):
            raise BillingUnavailable("Payments are not available for this account.")
        now = self.clock()
        with tx(self.c):
            plan = self.c.execute("SELECT * FROM billing_plan WHERE is_active=1").fetchone()
            if plan is None:
                raise BillingUnavailable("Membership is not available right now.")
            m = self.c.execute("SELECT * FROM billing_membership WHERE user_id=?", (user_id,)).fetchone()
            if m is not None and m["status"] == "SUSPENDED":
                raise BillingUnavailable("Membership purchases are paused for this account. Please contact support with /paysupport.")
            live = self.c.execute("SELECT * FROM billing_payment WHERE user_id=? AND status='PENDING' AND expires_at>? ORDER BY payment_id DESC LIMIT 1", (user_id, iso(now))).fetchone()
            if live is not None:
                old_plan = self.c.execute("SELECT * FROM billing_plan WHERE plan_id=?", (live["plan_id"],)).fetchone()
                return live, old_plan
            payload = secrets.token_urlsafe(24)                          # 32 url-safe chars, 192 bits, opaque: no ids inside
            ref = "AIH-" + secrets.token_hex(5).upper()
            self.c.execute("INSERT INTO billing_payment(internal_reference,user_id,plan_id,duration_days,telegram_payment_payload,currency,total_amount,status,created_at,expires_at,updated_at) "
                           "VALUES(?,?,?,?,?,?,?,'PENDING',?,?,?)",
                           (ref, user_id, plan["plan_id"], plan["duration_days"], payload, CURRENCY, plan["stars_price"], iso(now), iso(now + dt.timedelta(minutes=self.ttl)), iso(now)))
            if m is None:
                self.c.execute("INSERT INTO billing_membership(user_id,plan_id,status,created_at,updated_at) VALUES(?,?,'PENDING_PAYMENT',?,?)", (user_id, plan["plan_id"], iso(now), iso(now)))
            elif m["status"] == "INACTIVE":
                self.c.execute("UPDATE billing_membership SET status='PENDING_PAYMENT', updated_at=? WHERE membership_id=?", (iso(now), m["membership_id"]))
            row = self.c.execute("SELECT * FROM billing_payment WHERE telegram_payment_payload=?", (payload,)).fetchone()
            audit.record(self.c, "USER", user_id, "INVOICE_CREATED", "payment", row["payment_id"], user_id, self.clock, reference=ref, amount=plan["stars_price"], days=plan["duration_days"])
            return row, plan

    @staticmethod
    def invoice_params(payment, plan):
        """Exact sendInvoice fields for Stars: empty provider_token, currency XTR, exactly one price item."""
        return {"title": plan["name"], "description": plan["description"], "payload": payment["telegram_payment_payload"],
                "currency": CURRENCY, "prices": [{"label": plan["name"], "amount": payment["total_amount"]}]}

    def cancel_pending(self, payment_id, reason="invoice_send_failed"):
        with tx(self.c):
            cur = self.c.execute("UPDATE billing_payment SET status='CANCELLED', updated_at=? WHERE payment_id=? AND status='PENDING'", (iso(self.clock()), payment_id))
            if cur.rowcount:
                p = self.c.execute("SELECT user_id FROM billing_payment WHERE payment_id=?", (payment_id,)).fetchone()
                audit.record(self.c, "SYSTEM", None, "INVOICE_CANCELLED", "payment", payment_id, p["user_id"], self.clock, reason=reason)

    # ---------- 4.2 pre-checkout (fast: one indexed read, one tiny write) ----------
    def pre_checkout(self, q):
        """Returns (ok, error_message). Never raises for bad input. Anything we cannot positively verify is rejected."""
        try:
            return self._pre_checkout(q)
        except sqlite3.Error as e:
            event(log, logging.ERROR, "pre-checkout database error", error=type(e).__name__)
            return False, "We could not verify this payment right now. Nothing was charged. Please try again in a minute."

    def _reject(self, reason, user_id=None, entity=None, message="This payment could not be verified. Nothing was charged. Please start again from /membership."):
        try:
            with tx(self.c):
                audit.record(self.c, "TELEGRAM", user_id, "PRECHECKOUT_REJECTED", "payment", entity, user_id if valid_user_id(user_id) else None, self.clock, reason=reason)
        except sqlite3.Error:
            pass
        return False, message

    def _pre_checkout(self, q):
        if not isinstance(q, dict) or not isinstance(q.get("id"), str):
            return self._reject("malformed")
        frm = q.get("from")
        uid = frm.get("id") if isinstance(frm, dict) else None
        payload, cur, amt = q.get("invoice_payload"), q.get("currency"), q.get("total_amount")
        if not valid_user_id(uid):
            return self._reject("bad_user")
        if not isinstance(payload, str) or not PAYLOAD_RE.match(payload):
            return self._reject("bad_payload", uid)
        row = self.c.execute("SELECT * FROM billing_payment WHERE telegram_payment_payload=?", (payload,)).fetchone()
        if row is None:
            return self._reject("unknown_payload", uid)
        pid = row["payment_id"]
        if row["user_id"] != uid:
            return self._reject("wrong_user", uid, pid)
        if cur != row["currency"] or cur != CURRENCY:
            return self._reject("wrong_currency", uid, pid)
        if isinstance(amt, bool) or not isinstance(amt, int) or amt != row["total_amount"]:
            return self._reject("wrong_amount", uid, pid)
        if row["status"] != "PENDING":
            return self._reject("not_pending_" + row["status"].lower(), uid, pid, "This invoice is no longer valid. If you already paid, your membership will update shortly. Otherwise start again from /membership.")
        now = self.clock()
        if row["expires_at"] <= iso(now):
            return self._reject("invoice_expired", uid, pid, "This invoice has expired. Nothing was charged. Please start again from /membership.")
        m = self.c.execute("SELECT status FROM billing_membership WHERE user_id=?", (uid,)).fetchone()
        if m is not None and m["status"] == "SUSPENDED":
            return self._reject("suspended", uid, pid, "Purchases are paused for this account. Please contact support with /paysupport.")
        with tx(self.c):                                         # idempotent: a duplicate pre-checkout keeps the first timestamp, adds no audit row
            cur_ = self.c.execute("UPDATE billing_payment SET precheckout_ok_at=?, updated_at=? WHERE payment_id=? AND precheckout_ok_at IS NULL AND status='PENDING'", (iso(now), iso(now), pid))
            if cur_.rowcount:
                audit.record(self.c, "TELEGRAM", uid, "PRECHECKOUT_APPROVED", "payment", pid, uid, self.clock)
        return True, None

    # ---------- 4.3 successful payment ----------
    def process_successful_payment(self, from_user_id, sp):
        """Validates and applies one successful_payment. Idempotent. Raises sqlite3.Error on database failure (nothing is committed)."""
        if not valid_user_id(from_user_id) or not isinstance(sp, dict):
            return Outcome.INVALID, None
        charge, payload, cur, amt = sp.get("telegram_payment_charge_id"), sp.get("invoice_payload"), sp.get("currency"), sp.get("total_amount")
        if not (isinstance(charge, str) and 1 <= len(charge) <= 256) or not isinstance(payload, str) or isinstance(amt, bool) or not isinstance(amt, int) or not isinstance(cur, str):
            return Outcome.INVALID, None
        now = self.clock()
        with tx(self.c):
            row = self.c.execute("SELECT * FROM billing_payment WHERE telegram_payment_payload=?", (payload,)).fetchone() if PAYLOAD_RE.match(payload) else None
            other = self.c.execute("SELECT payment_id FROM billing_payment WHERE telegram_charge_id=?", (charge,)).fetchone()
            if row is None:
                if other is None:
                    audit.record(self.c, "TELEGRAM", from_user_id, "PAYMENT_UNMATCHED", "payment", None, from_user_id, self.clock, charge_id=charge, amount=amt, currency=cur)
                return Outcome.UNMATCHED, None
            pid = row["payment_id"]
            if row["status"] in ("PAID", "REFUNDED") or row["telegram_charge_id"] is not None:
                if row["telegram_charge_id"] == charge and row["payer_user_id"] == from_user_id and row["received_amount"] == amt and row["received_currency"] == cur:
                    return Outcome.DUPLICATE, row                          # same update again: nothing changes, nothing is audited twice
                audit.record(self.c, "TELEGRAM", from_user_id, "PAYMENT_DUPLICATE_CHARGE", "payment", pid, from_user_id, self.clock, charge_id=charge, amount=amt, note="second charge on an already fulfilled invoice, no extra time granted")
                return Outcome.REVIEW, row
            if other is not None:                                          # this charge id already belongs to a different payment
                audit.record(self.c, "TELEGRAM", from_user_id, "PAYMENT_DUPLICATE_CHARGE", "payment", pid, from_user_id, self.clock, charge_id=charge, note="charge id already recorded on another payment")
                return Outcome.REVIEW, row
            problems = []
            if row["user_id"] != from_user_id:
                problems.append("wrong_user")
            if cur != row["currency"] or cur != CURRENCY:
                problems.append("wrong_currency")
            if amt != row["total_amount"]:
                problems.append("wrong_amount")
            if row["precheckout_ok_at"] is None:
                problems.append("no_precheckout_approval")
            if row["status"] not in ("PENDING", "EXPIRED", "CANCELLED"):
                problems.append("status_" + row["status"].lower())
            if problems:
                self.c.execute("UPDATE billing_payment SET status='REVIEW', telegram_charge_id=?, payer_user_id=?, received_currency=?, received_amount=?, paid_at=?, updated_at=? WHERE payment_id=? AND status IN ('PENDING','EXPIRED','CANCELLED')",
                               (charge, from_user_id, cur, amt, iso(now), iso(now), pid))
                audit.record(self.c, "TELEGRAM", from_user_id, "PAYMENT_REVIEW", "payment", pid, row["user_id"], self.clock, problems=",".join(problems), charge_id=charge, amount=amt, currency=cur)
                return Outcome.REVIEW, row
            late = row["status"] != "PENDING"
            self.c.execute("UPDATE billing_payment SET status='PAID', telegram_charge_id=?, payer_user_id=?, received_currency=?, received_amount=?, paid_at=?, updated_at=? WHERE payment_id=? AND status IN ('PENDING','EXPIRED','CANCELLED')",
                           (charge, from_user_id, cur, amt, iso(now), iso(now), pid))
            m, kind = apply_paid_period(self.c, row["user_id"], row["plan_id"], row["duration_days"], now, "PAYMENT", self.clock)
            audit.record(self.c, "TELEGRAM", from_user_id, "PAYMENT_PAID", "payment", pid, row["user_id"], self.clock, charge_id=charge, amount=amt, late=late)
            audit.record(self.c, "SYSTEM", None, "MEMBERSHIP_" + kind, "membership", m["membership_id"], row["user_id"], self.clock, expires_at=m["expires_at"], payment_id=pid)
            if kind == "EXTENDED_WHILE_SUSPENDED":
                text = "Your payment was received, but membership access is paused for this account. Please contact support with /paysupport."
            else:
                text = f"Payment received. Your premium membership is active until {m['expires_at'][:10]} (UTC)."
                queue(self.c, "PROVISION", row["user_id"], f"prov:{pid}", {"membership_id": m["membership_id"]}, self.clock)
            queue(self.c, "NOTIFY", row["user_id"], f"paid:{pid}", {"text": text}, self.clock)
            return (Outcome.RENEWED if kind == "RENEWED" else Outcome.ACTIVATED), row

    # ---------- 4.4 abandoned invoices ----------
    def expire_pending(self):
        now = iso(self.clock())
        with tx(self.c):
            rows = self.c.execute("SELECT payment_id, user_id FROM billing_payment WHERE status='PENDING' AND expires_at<=?", (now,)).fetchall()
            for r in rows:
                self.c.execute("UPDATE billing_payment SET status='EXPIRED', updated_at=? WHERE payment_id=? AND status='PENDING'", (now, r["payment_id"]))
                audit.record(self.c, "SYSTEM", None, "INVOICE_EXPIRED", "payment", r["payment_id"], r["user_id"], self.clock)
        return len(rows)
