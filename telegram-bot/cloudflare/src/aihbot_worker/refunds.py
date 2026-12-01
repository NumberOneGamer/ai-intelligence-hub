"""Refunds on D1 (port of aihbot/refunds.py). Owner-only, idempotent, audited.

Rules kept from the Phase 5 service:
- Nothing is called refunded until Telegram's refundStarPayment returns true.
- A timeout or 5xx leaves the refund PROCESSING (outcome unknown). It is never retried blindly: a second call is a second refund.
- The payment row survives a refund (status REFUNDED).
D1 has no interactive transaction, so each step is one db.batch() gated on the refund's current status; a duplicate or concurrent call finds the gate closed."""
from .billing import audit_sql, outbox_sql
from .db import D1Error
from .telegram import TelegramError
from .timeutil import add_days, iso, parse, utcnow

REFUNDABLE = ("PAID", "REVIEW")


class RefundError(Exception):
    """Safe to show to the owner."""


class Refunds:
    def __init__(self, db, tg, config, clock=utcnow):
        self.db, self.tg, self.cfg, self.clock = db, tg, config, clock

    def _owner(self, actor):
        if not self.cfg.refunds_enabled:
            raise RefundError("Refund processing is switched off (REFUNDS_ENABLED is not true).")
        if self.cfg.owner_id is None or isinstance(actor, bool) or actor != self.cfg.owner_id:
            raise PermissionError("not authorised")

    async def refund_payment(self, actor, payment_id, reason=""):
        """Approve and process in one owner action. Returns (outcome, text). Outcomes: COMPLETED, FAILED, UNKNOWN."""
        self._owner(actor)
        now = self.clock()
        t = iso(now)
        p = await self.db.first("SELECT * FROM billing_payment WHERE payment_id=?", (payment_id,))
        if p is None or p["status"] not in REFUNDABLE or not p["telegram_charge_id"]:
            raise RefundError("Payment %s cannot be refunded (not found, not paid, or already refunded)." % payment_id)
        existing = await self.db.first("SELECT refund_id, status FROM billing_refund WHERE payment_id=?", (payment_id,))
        if existing is not None and existing["status"] != "FAILED":
            raise RefundError("Refund %s for this payment is already %s. %s" % (existing["refund_id"], existing["status"],
                              "Outcome unknown: check Telegram (Stars transactions) before doing anything else." if existing["status"] == "PROCESSING" else ""))
        if existing is None:
            # approve + claim in one batch: the unique index billing_refund_one_live makes a concurrent second insert fail
            try:
                res = await self.db.batch([
                    ("INSERT INTO billing_refund(payment_id,requested_by,reason,status,telegram_charge_id,processed_by,requested_at,updated_at) VALUES(?,?,?,'PROCESSING',?,?,?,?)",
                     (payment_id, actor, (reason or "")[:500], p["telegram_charge_id"], actor, t, t)),
                    audit_sql("ADMIN", actor, "REFUND_PROCESSING", "payment", payment_id, p["user_id"], now, reason=(reason or "")[:200])])
            except D1Error as e:
                if e.constraint:
                    raise RefundError("A refund for this payment is already in progress.") from None
                raise
            refund_id = res[0].last_row_id
            if refund_id is None:
                refund_id = (await self.db.first("SELECT refund_id FROM billing_refund WHERE payment_id=?", (payment_id,)))["refund_id"]
        else:                                           # FAILED earlier: Telegram answered with a definite error, so a retry is safe
            refund_id = existing["refund_id"]
            res = await self.db.batch([
                ("UPDATE billing_refund SET status='PROCESSING', processed_by=?, updated_at=? WHERE refund_id=? AND status='FAILED'", (actor, t, refund_id)),
                audit_sql("ADMIN", actor, "REFUND_RETRY", "payment", payment_id, p["user_id"], now)])
            if res[0].changes == 0:
                raise RefundError("Refund %s is no longer in a retryable state." % refund_id)
        payer = p["payer_user_id"] or p["user_id"]
        try:
            ok = await self.tg.refund_star_payment(payer, p["telegram_charge_id"])
        except TelegramError as e:
            if e.transient:
                # outcome unknown: stays PROCESSING, never claimed completed, never retried blindly
                await self.db.execute(*audit_sql("SYSTEM", None, "REFUND_OUTCOME_UNKNOWN", "refund", refund_id, p["user_id"], self.clock(), error="telegram error code %s" % e.code))
                return "UNKNOWN", "Refund %s: Telegram did not answer clearly (code %s). Outcome UNKNOWN. Check the Stars transaction in Telegram before retrying; the bot will not retry by itself." % (refund_id, e.code)
            await self._fail(refund_id, p["user_id"], "telegram error code %s: %s" % (e.code, e.description))
            return "FAILED", "Refund %s failed: Telegram said %s (%s). Nothing was refunded. You can run the command again." % (refund_id, e.code, e.description)
        if ok is not True:
            await self._fail(refund_id, p["user_id"], "telegram did not confirm the refund")
            return "FAILED", "Refund %s: Telegram did not confirm. Nothing assumed refunded." % refund_id
        await self._complete(refund_id, p, actor)
        return "COMPLETED", "Refund %s completed: %s Stars returned to user %s by Telegram. Their premium time from this payment (%s days) was removed." % (refund_id, p["total_amount"], payer, p["duration_days"])

    async def _fail(self, refund_id, user_id, err):
        now = self.clock()
        await self.db.batch([("UPDATE billing_refund SET status='FAILED', last_error=?, updated_at=? WHERE refund_id=? AND status='PROCESSING'", (err[:300], iso(now), refund_id)),
                             audit_sql("SYSTEM", None, "REFUND_FAILED", "refund", refund_id, user_id, now, error=err[:200])])

    async def _complete(self, refund_id, p, actor):
        """One gated batch: refund COMPLETED, payment REFUNDED, remove this payment's days from the membership, revoke access if nothing is left."""
        now = self.clock()
        t = iso(now)
        uid = p["user_id"]
        m = await self.db.first("SELECT * FROM billing_membership WHERE user_id=?", (uid,))
        gate = ("EXISTS (SELECT 1 FROM billing_refund WHERE refund_id=? AND status='PROCESSING')", (refund_id,))
        st = [("UPDATE billing_refund SET status='COMPLETED', completed_at=?, updated_at=?, last_error=NULL WHERE refund_id=? AND status='PROCESSING'", (t, t, refund_id)),
              ("UPDATE billing_payment SET status='REFUNDED', updated_at=? WHERE payment_id=? AND status IN ('PAID','REVIEW') AND EXISTS (SELECT 1 FROM billing_refund WHERE refund_id=? AND status='COMPLETED')", (t, p["payment_id"], refund_id))]
        effect = "none"
        if m is not None and m["expires_at"] and p["status"] == "PAID" and m["status"] in ("ACTIVE", "EXPIRING_SOON", "CANCELLED", "EXPIRED", "SUSPENDED"):
            new_exp = iso(add_days(parse(m["expires_at"]), -p["duration_days"]))
            gone = new_exp <= t
            cond = "EXISTS (SELECT 1 FROM billing_refund WHERE refund_id=? AND status='COMPLETED')"
            if gone and m["status"] != "SUSPENDED":
                effect = "revoked"
                st.append(("UPDATE billing_membership SET status='REFUNDED', expires_at=?, updated_at=? WHERE user_id=? AND " + cond, (t, t, uid, refund_id)))
                st.append(("UPDATE billing_entitlement SET status='REVOKED', revoked_at=? WHERE user_id=? AND status='ACTIVE' AND " + cond, (t, uid, refund_id)))
                st.append(outbox_sql("REVOKE", uid, "revoke:refund:%s" % refund_id, {}, now, gate=("EXISTS (SELECT 1 FROM billing_refund WHERE refund_id=? AND status='COMPLETED')", (refund_id,))))
            elif not gone:
                effect = "shortened"
                st.append(("UPDATE billing_membership SET expires_at=?, updated_at=? WHERE user_id=? AND " + cond, (new_exp, t, uid, refund_id)))
                st.append(("UPDATE billing_entitlement SET expires_at=? WHERE user_id=? AND status='ACTIVE' AND " + cond, (new_exp, uid, refund_id)))
        st.append(audit_sql("SYSTEM", None, "REFUND_COMPLETED", "refund", refund_id, uid, now, gate=("EXISTS (SELECT 1 FROM billing_refund WHERE refund_id=? AND status='COMPLETED')", (refund_id,)), payment_id=p["payment_id"], membership_effect=effect, amount=p["total_amount"]))
        st.append(outbox_sql("NOTIFY", uid, "refund-done:%s" % refund_id, {"text": "Your refund was processed by Telegram: the Stars return to your Telegram balance. Premium time from that payment has been removed."}, now,
                             gate=("EXISTS (SELECT 1 FROM billing_refund WHERE refund_id=? AND status='COMPLETED')", (refund_id,))))
        await self.db.batch(st)
