"""Billing core on D1: plans, checkout, pre-checkout, successful payment, expiry.

Business rules are the Phase 5 rules (telegram-bot/aihbot/payments.py, membership.py), unchanged. What changed is the mechanics:
D1 has no interactive transaction, so every money effect is ONE db.batch() whose statements are gated on
`billing_payment.fulfilled_at IS NULL` for the charge being processed. The first batch to run sets fulfilled_at as its last statement;
any duplicate or concurrent delivery finds the gate closed and changes nothing."""
import datetime as dt
import json
import re
import secrets

from .db import D1Error
from .timeutil import add_days, iso, parse, utcnow

PAYLOAD_RE = re.compile(r"^[A-Za-z0-9_\-]{16,128}$")
CURRENCY = "XTR"
ENTITLED = ("ACTIVE", "EXPIRING_SOON", "CANCELLED")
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
_FORBIDDEN = ("token", "secret", "password", "link", "payload", "authorization")


class BillingUnavailable(Exception):
    """Safe to show to the user."""


def valid_user_id(v):
    return isinstance(v, int) and not isinstance(v, bool) and 0 < v < 2 ** 52


def audit_sql(actor_type, actor_id, event, entity_type, entity_id, user_id, now, gate=None, **meta):
    """(sql, params) for one append-only audit row. With `gate=(sql_fragment, params)` the row is inserted only while the gate holds."""
    clean = {k: (v if isinstance(v, (int, float, bool, type(None))) else str(v)[:300]) for k, v in meta.items() if not any(f in k.lower() for f in _FORBIDDEN)}
    vals = (iso(now), actor_type, None if actor_id is None else str(actor_id), event, entity_type, None if entity_id is None else str(entity_id), user_id, json.dumps(clean, sort_keys=True))
    cols = "ts,actor_type,actor_id,event_type,entity_type,entity_id,user_id,metadata_json"
    if gate is None:
        return "INSERT INTO billing_audit_event(%s) VALUES(?,?,?,?,?,?,?,?)" % cols, vals
    frag, gp = gate
    return "INSERT INTO billing_audit_event(%s) SELECT ?,?,?,?,?,?,?,? WHERE %s" % (cols, frag), vals + tuple(gp)


def outbox_sql(kind, user_id, key, payload, now, gate=None):
    t = iso(now)
    vals = (key, kind, user_id, json.dumps(payload or {}), t, t, t)
    cols = "dedupe_key,kind,user_id,payload_json,next_attempt_at,created_at,updated_at"
    if gate is None:
        return "INSERT OR IGNORE INTO billing_outbox(%s) VALUES(?,?,?,?,?,?,?)" % cols, vals
    frag, gp = gate
    return "INSERT OR IGNORE INTO billing_outbox(%s) SELECT ?,?,?,?,?,?,? WHERE %s" % (cols, frag), vals + tuple(gp)


class Billing:
    def __init__(self, db, config, clock=utcnow):
        self.db, self.cfg, self.clock = db, config, clock

    # ---------- plan ----------
    async def sync_plan(self):
        """Makes the configured plan the one active plan. Idempotent. Returns the plan row or None when billing is not configured."""
        c = self.cfg
        if not c.billing_ready():
            return None
        now = iso(self.clock())
        cur = await self.db.first("SELECT * FROM billing_plan WHERE plan_id=?", (c.plan_id,))
        same = cur and (cur["name"], cur["description"], cur["stars_price"], cur["duration_days"], cur["is_active"]) == (c.plan_name, c.plan_description, c.stars_price, c.duration_days, 1)
        if not same:
            st = [("UPDATE billing_plan SET is_active=0, updated_at=? WHERE plan_id<>? AND is_active=1", (now, c.plan_id))]
            if cur is None:
                st.append(("INSERT INTO billing_plan(plan_id,name,description,stars_price,duration_days,currency,is_active,created_at,updated_at) VALUES(?,?,?,?,?,'XTR',1,?,?)",
                           (c.plan_id, c.plan_name, c.plan_description, c.stars_price, c.duration_days, now, now)))
                st.append(audit_sql("SYSTEM", None, "PLAN_CREATED", "plan", c.plan_id, None, self.clock(), stars_price=c.stars_price, duration_days=c.duration_days))
            else:
                st.append(("UPDATE billing_plan SET name=?, description=?, stars_price=?, duration_days=?, is_active=1, updated_at=? WHERE plan_id=?",
                           (c.plan_name, c.plan_description, c.stars_price, c.duration_days, now, c.plan_id)))
                st.append(audit_sql("SYSTEM", None, "PLAN_UPDATED", "plan", c.plan_id, None, self.clock(), old_price=cur["stars_price"], new_price=c.stars_price))
            await self.db.batch(st)
        return await self.db.first("SELECT * FROM billing_plan WHERE is_active=1")

    # ---------- 4.1 invoice ----------
    async def start_checkout(self, user_id):
        """Stores the PENDING payment first and returns (payment, plan); the caller sends the invoice afterwards. Reuses a live pending invoice."""
        if not valid_user_id(user_id):
            raise BillingUnavailable("Payments are not available for this account.")
        plan = await self.db.first("SELECT * FROM billing_plan WHERE is_active=1")
        if plan is None:
            plan = await self.sync_plan()
        if plan is None:
            raise BillingUnavailable("Membership is not available right now.")
        now = self.clock()
        m = await self.db.first("SELECT * FROM billing_membership WHERE user_id=?", (user_id,))
        if m is not None and m["status"] == "SUSPENDED":
            raise BillingUnavailable("Membership purchases are paused for this account. Please contact support with /paysupport.")
        for attempt in (0, 1):
            live = await self.db.first("SELECT * FROM billing_payment WHERE user_id=? AND status='PENDING' AND expires_at>? ORDER BY payment_id DESC LIMIT 1", (user_id, iso(now)))
            if live is not None:
                return live, await self.db.first("SELECT * FROM billing_plan WHERE plan_id=?", (live["plan_id"],))
            payload = secrets.token_urlsafe(24)
            ref = "AIH-" + secrets.token_hex(5).upper()
            t = iso(now)
            st = [("UPDATE billing_payment SET status='EXPIRED', updated_at=? WHERE user_id=? AND status='PENDING' AND expires_at<=?", (t, user_id, t)),
                  ("INSERT INTO billing_payment(internal_reference,user_id,plan_id,duration_days,telegram_payment_payload,currency,total_amount,status,created_at,expires_at,updated_at) VALUES(?,?,?,?,?,?,?,'PENDING',?,?,?)",
                   (ref, user_id, plan["plan_id"], plan["duration_days"], payload, CURRENCY, plan["stars_price"], t, iso(now + dt.timedelta(minutes=self.cfg.invoice_ttl_minutes)), t)),
                  ("INSERT INTO billing_membership(user_id,plan_id,status,created_at,updated_at) VALUES(?,?,'PENDING_PAYMENT',?,?) ON CONFLICT(user_id) DO UPDATE SET status='PENDING_PAYMENT', updated_at=excluded.updated_at WHERE billing_membership.status='INACTIVE'",
                   (user_id, plan["plan_id"], t, t)),
                  audit_sql("USER", user_id, "INVOICE_CREATED", "payment", ref, user_id, now, reference=ref, amount=plan["stars_price"], days=plan["duration_days"])]
            try:
                await self.db.batch(st)
            except D1Error as e:
                if e.constraint and attempt == 0:          # a concurrent /membership created the pending invoice first: reuse it
                    continue
                raise
            row = await self.db.first("SELECT * FROM billing_payment WHERE telegram_payment_payload=?", (payload,))
            return row, plan
        raise BillingUnavailable("Could not start checkout. Please try again.")

    @staticmethod
    def invoice_params(payment, plan):
        return {"title": plan["name"], "description": plan["description"], "payload": payment["telegram_payment_payload"],
                "currency": CURRENCY, "prices": [{"label": plan["name"], "amount": payment["total_amount"]}]}

    async def cancel_pending(self, payment_id, user_id, reason="invoice_send_failed"):
        now = self.clock()
        await self.db.batch([("UPDATE billing_payment SET status='CANCELLED', updated_at=? WHERE payment_id=? AND status='PENDING'", (iso(now), payment_id)),
                             audit_sql("SYSTEM", None, "INVOICE_CANCELLED", "payment", payment_id, user_id, now, gate=("changes() > 0", ()), reason=reason)])

    # ---------- 4.2 pre-checkout: answered inside the request ----------
    async def pre_checkout(self, q):
        """Returns (ok, error_message). Anything not positively verified is rejected. A database failure rejects (nothing is charged)."""
        try:
            return await self._pre_checkout(q)
        except D1Error:
            return False, "We could not verify this payment right now. Nothing was charged. Please try again in a minute."

    async def _reject(self, reason, user_id=None, entity=None, message="This payment could not be verified. Nothing was charged. Please start again from /membership."):
        try:
            await self.db.execute(*audit_sql("TELEGRAM", user_id, "PRECHECKOUT_REJECTED", "payment", entity, user_id if valid_user_id(user_id) else None, self.clock(), reason=reason))
        except D1Error:
            pass
        return False, message

    async def _pre_checkout(self, q):
        if not isinstance(q, dict) or not isinstance(q.get("id"), str):
            return await self._reject("malformed")
        frm = q.get("from")
        uid = frm.get("id") if isinstance(frm, dict) else None
        payload, cur, amt = q.get("invoice_payload"), q.get("currency"), q.get("total_amount")
        if not valid_user_id(uid):
            return await self._reject("bad_user")
        if not isinstance(payload, str) or not PAYLOAD_RE.match(payload):
            return await self._reject("bad_payload", uid)
        row = await self.db.first("SELECT p.*, (SELECT status FROM billing_membership WHERE user_id=p.user_id) AS mstatus FROM billing_payment p WHERE telegram_payment_payload=?", (payload,))
        if row is None:
            return await self._reject("unknown_payload", uid)
        pid = row["payment_id"]
        if row["user_id"] != uid:
            return await self._reject("wrong_user", uid, pid)
        if cur != row["currency"] or cur != CURRENCY:
            return await self._reject("wrong_currency", uid, pid)
        if isinstance(amt, bool) or not isinstance(amt, int) or amt != row["total_amount"]:
            return await self._reject("wrong_amount", uid, pid)
        if row["status"] != "PENDING":
            return await self._reject("not_pending_" + row["status"].lower(), uid, pid, "This invoice is no longer valid. If you already paid, your membership will update shortly. Otherwise start again from /membership.")
        now = self.clock()
        if row["expires_at"] <= iso(now):
            return await self._reject("invoice_expired", uid, pid, "This invoice has expired. Nothing was charged. Please start again from /membership.")
        if row["mstatus"] == "SUSPENDED":
            return await self._reject("suspended", uid, pid, "Purchases are paused for this account. Please contact support with /paysupport.")
        t = iso(now)
        await self.db.batch([("UPDATE billing_payment SET precheckout_ok_at=?, updated_at=? WHERE payment_id=? AND precheckout_ok_at IS NULL AND status='PENDING'", (t, t, pid)),
                             audit_sql("TELEGRAM", uid, "PRECHECKOUT_APPROVED", "payment", pid, uid, now, gate=("changes() > 0", ()))])
        return True, None

    # ---------- 4.3 successful payment ----------
    async def process_successful_payment(self, from_user_id, sp):
        """Returns (outcome, payment_row). Idempotent. Raises D1Error when the database fails (nothing is committed, the caller must make Telegram retry)."""
        if not valid_user_id(from_user_id) or not isinstance(sp, dict):
            return "INVALID", None
        charge, payload, cur, amt = sp.get("telegram_payment_charge_id"), sp.get("invoice_payload"), sp.get("currency"), sp.get("total_amount")
        if not (isinstance(charge, str) and 1 <= len(charge) <= 256) or not isinstance(payload, str) or isinstance(amt, bool) or not isinstance(amt, int) or not isinstance(cur, str):
            return "INVALID", None
        now = self.clock()
        row = await self.db.first("SELECT * FROM billing_payment WHERE telegram_payment_payload=?", (payload,)) if PAYLOAD_RE.match(payload) else None
        other = await self.db.first("SELECT payment_id FROM billing_payment WHERE telegram_charge_id=?", (charge,))
        if row is None:
            if other is None:
                await self.db.execute(*audit_sql("TELEGRAM", from_user_id, "PAYMENT_UNMATCHED", "payment", None, from_user_id, now, charge_id=charge, amount=amt, currency=cur))
            return "UNMATCHED", None
        pid = row["payment_id"]
        if row["status"] in ("PAID", "REFUNDED") or row["telegram_charge_id"] is not None:
            return await self._already(row, charge, from_user_id, amt, cur, now)
        if other is not None:
            await self.db.execute(*audit_sql("TELEGRAM", from_user_id, "PAYMENT_DUPLICATE_CHARGE", "payment", pid, from_user_id, now, charge_id=charge, note="charge id already recorded on another payment"))
            return "REVIEW", row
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
        t = iso(now)
        gate = ("EXISTS (SELECT 1 FROM billing_payment WHERE payment_id=? AND telegram_charge_id=? AND fulfilled_at IS NULL)", (pid, charge))
        set_marker = ("UPDATE billing_payment SET fulfilled_at=? WHERE payment_id=? AND telegram_charge_id=? AND fulfilled_at IS NULL", (t, pid, charge))
        guard = "WHERE payment_id=? AND telegram_charge_id IS NULL AND status IN ('PENDING','EXPIRED','CANCELLED')"
        if problems:
            st = [("UPDATE billing_payment SET status='REVIEW', telegram_charge_id=?, payer_user_id=?, received_currency=?, received_amount=?, paid_at=?, updated_at=? " + guard,
                   (charge, from_user_id, cur, amt, t, t, pid)),
                  audit_sql("TELEGRAM", from_user_id, "PAYMENT_REVIEW", "payment", pid, row["user_id"], now, gate=gate, problems=",".join(problems), charge_id=charge, amount=amt, currency=cur),
                  set_marker]
            try:
                res = await self.db.batch(st)
            except D1Error as e:
                if e.constraint:                        # the charge id was recorded concurrently
                    return "REVIEW", row
                raise
            if res[0].changes == 0:
                return await self._already(await self.db.first("SELECT * FROM billing_payment WHERE payment_id=?", (pid,)), charge, from_user_id, amt, cur, now)
            return "REVIEW", row
        # verified: compute the membership change with the Phase 5 rules, then apply everything in one gated batch
        m = await self.db.first("SELECT * FROM billing_membership WHERE user_id=?", (row["user_id"],))
        dur = row["duration_days"]
        suspended = False
        if m is None:
            kind, new = "ACTIVATED", dict(plan_id=row["plan_id"], status="ACTIVE", source="PAYMENT", starts_at=t, expires_at=iso(add_days(now, dur)), cancelled_at=None)
        elif m["status"] == "SUSPENDED":
            base = parse(m["expires_at"]) if m["expires_at"] and m["expires_at"] > t else now
            kind, suspended = "EXTENDED_WHILE_SUSPENDED", True
            new = dict(plan_id=m["plan_id"], status="SUSPENDED", source=m["source"], starts_at=m["starts_at"], expires_at=iso(add_days(base, dur)), cancelled_at=m["cancelled_at"])
        elif m["status"] in ENTITLED and m["expires_at"] and m["expires_at"] > t:
            if "ACTIVE" not in TRANSITIONS[m["status"]]:
                raise D1Error("illegal membership transition")
            kind, new = "RENEWED", dict(plan_id=row["plan_id"], status="ACTIVE", source="PAYMENT", starts_at=m["starts_at"], expires_at=iso(add_days(parse(m["expires_at"]), dur)), cancelled_at=None)
        else:
            if "ACTIVE" not in TRANSITIONS.get(m["status"], ()):
                raise D1Error("illegal membership transition")
            kind, new = "ACTIVATED", dict(plan_id=row["plan_id"], status="ACTIVE", source="PAYMENT", starts_at=t, expires_at=iso(add_days(now, dur)), cancelled_at=None)
        if suspended:
            text = "Your payment was received, but membership access is paused for this account. Please contact support with /paysupport."
        else:
            text = "Payment received. Your premium membership is active until %s (UTC)." % new["expires_at"][:10]
        st = [("UPDATE billing_payment SET status='PAID', telegram_charge_id=?, payer_user_id=?, received_currency=?, received_amount=?, paid_at=?, updated_at=? " + guard,
               (charge, from_user_id, cur, amt, t, t, pid)),
              ("INSERT INTO billing_membership(user_id,plan_id,status,source,starts_at,expires_at,cancelled_at,created_at,updated_at) SELECT ?,?,?,?,?,?,?,?,? WHERE " + gate[0] +
               " ON CONFLICT(user_id) DO UPDATE SET plan_id=excluded.plan_id, status=excluded.status, source=excluded.source, starts_at=excluded.starts_at, expires_at=excluded.expires_at, cancelled_at=excluded.cancelled_at, updated_at=excluded.updated_at",
               (row["user_id"], new["plan_id"], new["status"], new["source"], new["starts_at"], new["expires_at"], new["cancelled_at"], t, t) + gate[1])]
        if not suspended:
            st.append(("INSERT INTO billing_entitlement(user_id,entitlement_type,status,granted_at,expires_at) SELECT ?,'PREMIUM','ACTIVE',?,? WHERE " + gate[0] +
                       " ON CONFLICT(user_id,entitlement_type) DO UPDATE SET status='ACTIVE', granted_at=CASE WHEN billing_entitlement.status<>'ACTIVE' THEN excluded.granted_at ELSE billing_entitlement.granted_at END, expires_at=excluded.expires_at, revoked_at=NULL",
                       (row["user_id"], t, new["expires_at"]) + gate[1]))
        st.append(audit_sql("TELEGRAM", from_user_id, "PAYMENT_PAID", "payment", pid, row["user_id"], now, gate=gate, charge_id=charge, amount=amt, late=row["status"] != "PENDING"))
        st.append(audit_sql("SYSTEM", None, "MEMBERSHIP_" + kind, "membership", row["user_id"], row["user_id"], now, gate=gate, expires_at=new["expires_at"], payment_id=pid))
        if not suspended and self.cfg.channel_id:
            st.append(outbox_sql("PROVISION", row["user_id"], "prov:%s" % pid, {"payment_id": pid}, now, gate=gate))
        st.append(outbox_sql("NOTIFY", row["user_id"], "paid:%s" % pid, {"text": text}, now, gate=gate))
        st.append(set_marker)
        try:
            res = await self.db.batch(st)
        except D1Error as e:
            if e.constraint:
                return "REVIEW", row
            raise
        if res[0].changes == 0:                         # another delivery won the race
            return await self._already(await self.db.first("SELECT * FROM billing_payment WHERE payment_id=?", (pid,)), charge, from_user_id, amt, cur, now)
        return ("RENEWED" if kind == "RENEWED" else "ACTIVATED"), row

    async def _already(self, row, charge, uid, amt, cur, now):
        if row["telegram_charge_id"] == charge and row["payer_user_id"] == uid and row["received_amount"] == amt and row["received_currency"] == cur:
            return "DUPLICATE", row
        await self.db.execute(*audit_sql("TELEGRAM", uid, "PAYMENT_DUPLICATE_CHARGE", "payment", row["payment_id"], uid, now, charge_id=charge, amount=amt, note="second charge on an already fulfilled invoice, no extra time granted"))
        return "REVIEW", row

    # ---------- expiry (cron) ----------
    async def expire_invoices(self):
        t = iso(self.clock())
        res = await self.db.batch([
            ("UPDATE billing_payment SET status='EXPIRED', updated_at=? WHERE payment_id IN (SELECT payment_id FROM billing_payment WHERE status='PENDING' AND expires_at<=? LIMIT 100) RETURNING payment_id", (t, t))])
        return len(res[0].rows)

    async def expire_memberships(self, limit=50):
        """Moves lapsed memberships to EXPIRED, expires the entitlement and queues a REVOKE per user, in one batch."""
        now = self.clock()
        t = iso(now)
        sel = "status IN ('ACTIVE','EXPIRING_SOON','CANCELLED') AND expires_at<=?"
        res = await self.db.batch([
            ("UPDATE billing_membership SET status='EXPIRED', updated_at=? WHERE membership_id IN (SELECT membership_id FROM billing_membership WHERE " + sel + " LIMIT ?) RETURNING user_id, expires_at", (t, t, limit)),
            ("UPDATE billing_entitlement SET status='EXPIRED', revoked_at=? WHERE status='ACTIVE' AND user_id IN (SELECT user_id FROM billing_membership WHERE status='EXPIRED' AND updated_at=?)", (t, t)),
            ("INSERT OR IGNORE INTO billing_outbox(dedupe_key,kind,user_id,payload_json,next_attempt_at,created_at,updated_at) SELECT 'revoke:'||user_id||':'||expires_at,'REVOKE',user_id,'{}',?,?,? FROM billing_membership WHERE status='EXPIRED' AND updated_at=?", (t, t, t, t)),
            ("INSERT INTO billing_audit_event(ts,actor_type,event_type,entity_type,entity_id,user_id,metadata_json) SELECT ?,'SYSTEM','MEMBERSHIP_EXPIRED','membership',user_id,user_id,'{}' FROM billing_membership WHERE status='EXPIRED' AND updated_at=?", (t, t))])
        return len(res[0].rows)
