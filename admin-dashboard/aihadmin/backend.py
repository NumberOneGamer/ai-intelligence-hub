"""Administrative application service. Every public method takes the authenticated Principal first and enforces
authorization HERE (server side). Reads are read-only SQL over the authoritative tables. Every state change goes through the
existing Phase 5/6 services (AdminService, RefundService, PublishingService, AdminPublishingService); this module never
writes business tables. It writes only admin_* tables (notes, accounts, alerts, audit)."""
import json, re
from . import _deps  # noqa: F401
from . import alerts, analytics, auditlog, exports, health, rbac
from .auth import AuthError, hash_password
from .db import DATA_ORIGINS, data_origin
from aihbot.admin import AdminService
from aihbot.config import redact
from aihbot.timeutil import iso, parse, utcnow
from aihpub.admin import AdminPublishingService
from aihpub.states import PublishingError

_SENSITIVE_META = ("token", "secret", "password", "link", "payload", "authorization", "channel_id")


class RefusedError(Exception):
    """A high-risk operation was refused (missing reason or confirmation, policy gate, self-modification)."""


def _clean(v, n=300):
    return redact(str(v))[:n]


class Backend:
    def __init__(self, conn, cfg, memberships, refunds, pub_service, pub_cfg=None, provisioning=None, clock=utcnow, auth=None, config_errors=()):
        self.c, self.cfg, self.clock, self.auth = conn, cfg, clock, auth
        self.memberships, self.refunds, self.pub, self.pub_cfg = memberships, refunds, pub_service, pub_cfg
        self.admin_svc = AdminService(conn, cfg.admin_user_ids, memberships, refunds, provisioning, clock)
        self.pub_admin = AdminPublishingService(conn, cfg.admin_user_ids, clock)
        self.config_errors = tuple(config_errors)

    # ------------------------------------------------------------------ guards
    def _need(self, p, perm, action=None, entity=None):
        if p is None or not rbac.allowed(getattr(p, "role", None), perm):
            auditlog.record(self.c, p, action or perm, "permission", entity, "DENIED", f"requires {perm}", self.clock)
            raise PermissionError("not authorised")

    def _high_risk(self, p, perm, action, entity_type, entity_id, reason, confirm):
        self._need(p, perm, action, entity_id)
        if not confirm or not isinstance(reason, str) or len(reason.strip()) < 5:
            auditlog.record(self.c, p, action, entity_type, entity_id, "REFUSED", "missing reason or confirmation", self.clock)
            raise RefusedError("a reason of at least 5 characters and an explicit confirmation are required")

    def _tg(self, p):
        """The Telegram identity the Phase 5/6 services recognise. The dashboard account must be linked to an id on the
        backend allowlist, otherwise no state-changing backend call is possible."""
        tg = p.telegram_user_id
        if tg is None or tg not in self.cfg.admin_user_ids:
            auditlog.record(self.c, p, "BACKEND_IDENTITY", "admin_account", p.admin_id, "REFUSED", "account not linked to an allowlisted Telegram admin id", self.clock)
            raise PermissionError("this dashboard account is not linked to an authorised Telegram administrator id")
        return tg

    def _do(self, p, action, entity_type, entity_id, reason, fn, **meta):
        try:
            res = fn()
        except (PermissionError, RefusedError):
            raise
        except Exception as e:  # noqa: BLE001  business refusal or failure: audited, then re-raised unchanged
            auditlog.record(self.c, p, action, entity_type, entity_id, "FAILED", reason, self.clock, error=_clean(e), **meta)
            raise
        auditlog.record(self.c, p, action, entity_type, entity_id, "OK", reason, self.clock, **meta)
        return res

    def _page(self, page, per=None):
        per = min(max(int(per or self.cfg.page_size), 1), 100)
        page = max(int(page or 1), 1)
        return per, (page - 1) * per, page

    def _rows(self, sql, args, page, per=None, count_sql=None, count_args=None):
        per, off, page = self._page(page, per)
        total = self.c.execute(count_sql or f"SELECT count(*) FROM ({sql})", count_args if count_args is not None else args).fetchone()[0]
        rows = [dict(r) for r in self.c.execute(sql + " LIMIT ? OFFSET ?", (*args, per, off))]
        return {"rows": rows, "page": page, "per_page": per, "total": total, "pages": max((total + per - 1) // per, 1)}

    def origin(self):
        return data_origin(self.c)

    # ------------------------------------------------------------------ overview / analytics
    def overview(self, p, since=None, until=None):
        self._need(p, "overview.view")
        s, u = analytics.period(since, until, self.clock)
        fin = rbac.allowed(p.role, "overview.finance")
        snap = analytics.snapshot(self.c, s, u, self.clock, include_financial=fin)
        snap["system"] = {k: v["status"] for k, v in health.check(self.c, self.pub_cfg, self.clock).items()} if rbac.allowed(p.role, "health.view") else None
        snap["recent_activity"] = self._recent_activity(p)
        snap["financial_visible"] = fin
        return snap

    def _recent_activity(self, p, n=8):
        if not rbac.allowed(p.role, "audit.view"):
            return []
        return [dict(r) for r in self.c.execute("SELECT ts,actor_role,action,entity_type,entity_id,result FROM admin_audit ORDER BY audit_id DESC LIMIT ?", (n,))]

    def analytics_view(self, p, since=None, until=None):
        self._need(p, "analytics.view")
        s, u = analytics.period(since, until, self.clock)
        return analytics.snapshot(self.c, s, u, self.clock, include_financial=rbac.allowed(p.role, "analytics.finance"))

    def research_view(self, p, category=None):
        self._need(p, "research.view")
        return {"metrics": analytics.research(self.c, category=category), "breakdowns": analytics.research_breakdowns(self.c, category), "category": category}

    def channels_view(self, p, since=None, until=None):
        self._need(p, "channels.view")
        s, u = analytics.period(since, until, self.clock)
        cfgd = self.pub_cfg.describe() if self.pub_cfg else {"configured": False}
        dist = [dict(r) for r in self.c.execute("SELECT COALESCE(audience,'UNASSIGNED') audience, status, count(*) n FROM pub_publication GROUP BY 1,2 ORDER BY 1,2")]
        targets = [dict(r) for r in self.c.execute("SELECT target_type, status, count(*) n FROM pub_target GROUP BY 1,2 ORDER BY 1,2")]
        return {"config": cfgd, "metrics": analytics.channels(self.c, s, u), "distribution": dist, "targets": targets, "since": s, "until": u}

    # ------------------------------------------------------------------ users
    def users_list(self, p, q=None, page=1):
        self._need(p, "users.view")
        where, args = "1=1", []
        q = (q or "").strip()
        if q:
            if not q.isdigit():
                raise ValueError("search by Telegram user id (digits only). Usernames are not stored by design (ADR 0011).")
            where += " AND u.user_id=?"; args.append(int(q))
        sql = ("SELECT u.user_id, u.first_seen_at, u.last_seen_at, u.status account_status, u.onboarded, m.status membership_status, e.status entitlement_status "
               f"FROM bot_user u LEFT JOIN billing_membership m ON m.user_id=u.user_id LEFT JOIN billing_entitlement e ON e.user_id=u.user_id AND e.entitlement_type='PREMIUM' WHERE {where} ORDER BY u.user_id DESC")
        return self._rows(sql, args, page, count_sql=f"SELECT count(*) FROM bot_user u WHERE {where}", count_args=args)

    def user_detail(self, p, user_id):
        self._need(p, "users.view", "USER_VIEWED", user_id)
        if not isinstance(user_id, int) or user_id <= 0:
            raise ValueError("invalid user id")
        u = self.c.execute("SELECT user_id,first_seen_at,last_seen_at,status,onboarded FROM bot_user WHERE user_id=?", (user_id,)).fetchone()
        m = self.c.execute("SELECT * FROM billing_membership WHERE user_id=?", (user_id,)).fetchone()
        if u is None and m is None:
            raise LookupError("no such user")
        d = {"user": dict(u) if u else None, "username": "not stored (data minimisation, ADR 0011)",
             "membership": dict(m) if m else None, "view": self.memberships.view(user_id) if m else None,
             "entitlement": dict(e) if (e := self.c.execute("SELECT status,granted_at,expires_at,revoked_at FROM billing_entitlement WHERE user_id=?", (user_id,)).fetchone()) else None,
             "provisioning": self.admin_svc._prov_rows(user_id)[:20],
             "notes": [dict(r) for r in self.c.execute("SELECT n.note_id,n.note,n.created_at,a.username author FROM admin_note n JOIN admin_account a ON a.admin_id=n.author_id WHERE entity_type='user' AND entity_id=? ORDER BY note_id DESC", (str(user_id),))],
             "audit": [dict(r) for r in self.c.execute("SELECT ts,actor_type,actor_id,event_type,entity_type,entity_id FROM billing_audit_event WHERE user_id=? ORDER BY audit_id DESC LIMIT 50", (user_id,))],
             "payments": None, "refunds": None}
        d["discrepancy"] = self._discrepancy(d)
        if rbac.allowed(p.role, "payments.view"):
            d["payments"] = [dict(r) for r in self.c.execute("SELECT payment_id,internal_reference,total_amount,currency,status,created_at,paid_at FROM billing_payment WHERE user_id=? ORDER BY payment_id DESC", (user_id,))]
        if rbac.allowed(p.role, "refunds.view"):
            d["refunds"] = [dict(r) for r in self.c.execute("SELECT r.refund_id,r.payment_id,r.status,r.requested_at,r.completed_at FROM billing_refund r JOIN billing_payment pm USING(payment_id) WHERE pm.user_id=? ORDER BY refund_id DESC", (user_id,))]
        return d

    @staticmethod
    def _discrepancy(d):
        """Membership versus entitlement disagreement, shown for review. Informational only."""
        m, e = d["membership"], d["entitlement"]
        if not m:
            return None
        if m["status"] in ("ACTIVE", "EXPIRING_SOON", "CANCELLED") and (e is None or e["status"] != "ACTIVE"):
            return "membership is in an entitled state but the entitlement is not ACTIVE"
        if m["status"] in ("SUSPENDED", "EXPIRED", "REFUNDED") and e and e["status"] == "ACTIVE":
            return "entitlement is ACTIVE although the membership is " + m["status"]
        return None

    # ------------------------------------------------------------------ memberships
    def memberships_list(self, p, state=None, plan=None, user_id=None, starts_from=None, starts_to=None, expires_from=None, expires_to=None, view="all", page=1):
        self._need(p, "memberships.view")
        now = iso(self.clock())
        where, args = ["1=1"], []
        if view == "active":
            where.append("m.status IN ('ACTIVE','EXPIRING_SOON','CANCELLED') AND m.expires_at>?"); args.append(now)
        elif view == "expiring":
            where.append("m.status IN ('ACTIVE','EXPIRING_SOON','CANCELLED') AND m.expires_at>? AND m.expires_at<=?"); args += [now, iso(self.clock() + __import__("datetime").timedelta(days=7))]
        elif view == "expired":
            where.append("(m.status='EXPIRED' OR (m.status IN ('ACTIVE','EXPIRING_SOON','CANCELLED') AND m.expires_at<=?))"); args.append(now)
        elif view == "cancelled":
            where.append("m.status='CANCELLED'")
        elif view != "all":
            raise ValueError("unknown view")
        for col, val in (("m.status", state), ("m.plan_id", plan)):
            if val:
                where.append(f"{col}=?"); args.append(val)
        if user_id:
            if not str(user_id).isdigit():
                raise ValueError("user id must be digits")
            where.append("m.user_id=?"); args.append(int(user_id))
        for col, op, val in (("m.starts_at", ">=", starts_from), ("m.starts_at", "<", starts_to), ("m.expires_at", ">=", expires_from), ("m.expires_at", "<", expires_to)):
            if val:
                where.append(f"{col}{op}?"); args.append(analytics.period(val, None, self.clock)[0] if len(str(val)) == 10 else val)
        w = " AND ".join(where)
        sql = ("SELECT m.membership_id,m.user_id,m.plan_id,m.status,m.source,m.starts_at,m.expires_at,m.cancelled_at,e.status entitlement_status "
               f"FROM billing_membership m LEFT JOIN billing_entitlement e ON e.user_id=m.user_id WHERE {w} ORDER BY m.expires_at, m.membership_id")
        r = self._rows(sql, args, page, count_sql=f"SELECT count(*) FROM billing_membership m WHERE {w}")
        r["plan_status_note"] = "Plan terms (one plan, price, 30 days, manual renewal) are PROPOSED owner decisions unless the repository records approval."
        return r

    def membership_grant(self, p, user_id, days, reason, confirm=False):
        self._high_risk(p, "memberships.change", "MEMBERSHIP_GRANT", "user", user_id, reason, confirm)
        tg = self._tg(p)
        return self._do(p, "MEMBERSHIP_GRANT", "user", user_id, reason, lambda: self.admin_svc.grant(tg, user_id, days, reason), days=days)

    def membership_suspend(self, p, user_id, reason, confirm=False):
        self._high_risk(p, "memberships.change", "MEMBERSHIP_SUSPEND", "user", user_id, reason, confirm)
        tg = self._tg(p)
        return self._do(p, "MEMBERSHIP_SUSPEND", "user", user_id, reason, lambda: self.admin_svc.suspend(tg, user_id, reason))

    def membership_reinstate(self, p, user_id, reason, confirm=False):
        self._high_risk(p, "memberships.change", "MEMBERSHIP_REINSTATE", "user", user_id, reason, confirm)
        tg = self._tg(p)
        return self._do(p, "MEMBERSHIP_REINSTATE", "user", user_id, reason, lambda: self.admin_svc.reinstate(tg, user_id, reason))

    # ------------------------------------------------------------------ payments / refunds
    def payments_list(self, p, user_id=None, status=None, since=None, until=None, q=None, page=1):
        self._need(p, "payments.view")
        where, args = ["1=1"], []
        if user_id:
            if not str(user_id).isdigit():
                raise ValueError("user id must be digits")
            where.append("user_id=?"); args.append(int(user_id))
        if status:
            if status not in ("PENDING", "PAID", "REVIEW", "EXPIRED", "CANCELLED", "REFUNDED"):
                raise ValueError("unknown payment status")
            where.append("status=?"); args.append(status)
        if since or until:
            s, u = analytics.period(since, until, self.clock, default_days=3650)
            where.append("created_at>=? AND created_at<?"); args += [s, u]
        if q:
            where.append("internal_reference LIKE ? ESCAPE '\\'"); args.append("%" + re.sub(r"([%_\\])", r"\\\1", q.strip())[:64] + "%")
        w = " AND ".join(where)
        sql = f"SELECT payment_id,internal_reference,user_id,plan_id,total_amount,currency,status,created_at,paid_at FROM billing_payment WHERE {w} ORDER BY payment_id DESC"
        r = self._rows(sql, args, page)
        for row in r["rows"]:
            row["classification"] = self.classify_payment(row["status"])
        r["origin"] = self.origin()
        return r

    @staticmethod
    def classify_payment(status):
        return {"PENDING": "Pending invoice (not revenue)", "PAID": "Payment confirmed", "REVIEW": "Ambiguous: money reported, unmatched (not revenue)",
                "EXPIRED": "Failed: expired unpaid", "CANCELLED": "Failed: cancelled", "REFUNDED": "Refunded (was confirmed)"}.get(status, status)

    def payment_detail(self, p, payment_id):
        self._need(p, "payments.view", "PAYMENT_VIEWED", payment_id)
        cols = ("payment_id,internal_reference,user_id,plan_id,duration_days,currency,total_amount,status,payer_user_id,received_currency,received_amount,"
                "precheckout_ok_at,created_at,expires_at,paid_at,updated_at")   # telegram_payment_payload is never selected
        r = self.c.execute(f"SELECT {cols} FROM billing_payment WHERE payment_id=?", (payment_id,)).fetchone()
        if r is None:
            raise LookupError("no such payment")
        d = dict(r)
        d["classification"] = self.classify_payment(d["status"])
        if rbac.allowed(p.role, "payments.charge_id"):
            d["telegram_charge_id"] = self.c.execute("SELECT telegram_charge_id FROM billing_payment WHERE payment_id=?", (payment_id,)).fetchone()[0]
        else:
            d["telegram_charge_id"] = "(hidden for your role)"
        d["membership"] = dict(m) if (m := self.c.execute("SELECT membership_id,status,starts_at,expires_at,source FROM billing_membership WHERE user_id=?", (d["user_id"],)).fetchone()) else None
        d["refunds"] = [dict(x) for x in self.c.execute("SELECT refund_id,status,requested_at,completed_at,last_error FROM billing_refund WHERE payment_id=?", (payment_id,))]
        d["audit"] = [dict(x) for x in self.c.execute("SELECT ts,actor_type,event_type,metadata_json FROM billing_audit_event WHERE entity_type='payment' AND entity_id=? ORDER BY audit_id DESC LIMIT 30", (str(payment_id),))]
        d["notes"] = [dict(x) for x in self.c.execute("SELECT n.note,n.created_at,a.username author FROM admin_note n JOIN admin_account a ON a.admin_id=n.author_id WHERE entity_type='payment' AND entity_id=? ORDER BY note_id DESC", (str(payment_id),))]
        d["origin"] = self.origin()
        return d

    def refunds_list(self, p, status=None, page=1):
        self._need(p, "refunds.view")
        where, args = "1=1", []
        if status:
            where, args = "r.status=?", [status]
        sql = (f"SELECT r.refund_id,r.payment_id,pm.user_id,pm.total_amount,r.status,r.requested_at,r.updated_at,r.completed_at,r.processed_by FROM billing_refund r JOIN billing_payment pm USING(payment_id) WHERE {where} ORDER BY r.refund_id DESC")
        res = self._rows(sql, args, page)
        res["processing"] = self.refund_processing_state()
        return res

    def refund_processing_state(self):
        enabled = bool(getattr(self.refunds, "enabled", False)) and getattr(self.refunds, "entitlement_policy", None) is not None
        return {"enabled": enabled, "policy": "APPROVED" if enabled else "PENDING (no owner-approved refund policy: production refund processing is disabled; internal review stays available)"}

    def refund_detail(self, p, refund_id):
        self._need(p, "refunds.view", "REFUND_VIEWED", refund_id)
        r = self.c.execute("SELECT r.refund_id,r.payment_id,r.requested_by,r.reason,r.status,r.processed_by,r.last_error,r.requested_at,r.updated_at,r.completed_at,pm.user_id,pm.total_amount,pm.internal_reference FROM billing_refund r JOIN billing_payment pm USING(payment_id) WHERE refund_id=?", (refund_id,)).fetchone()
        if r is None:
            raise LookupError("no such refund")
        d = dict(r)
        d["ambiguous"] = d["status"] == "PROCESSING"
        d["processing"] = self.refund_processing_state()
        d["audit"] = [dict(x) for x in self.c.execute("SELECT ts,actor_type,actor_id,event_type FROM billing_audit_event WHERE entity_type='refund' AND entity_id=? ORDER BY audit_id DESC LIMIT 30", (str(refund_id),))]
        return d

    def refund_review(self, p, refund_id, step, note="", confirm=False):
        if step not in ("start", "approve", "reject"):
            raise ValueError("unknown review step")
        self._high_risk(p, "refunds.review", "REFUND_" + step.upper(), "refund", refund_id, note if step != "start" else (note or "start review"), confirm)
        tg = self._tg(p)
        fn = {"start": lambda: self.admin_svc.refund_start_review(tg, refund_id), "approve": lambda: self.admin_svc.refund_approve(tg, refund_id, note),
              "reject": lambda: self.admin_svc.refund_reject(tg, refund_id, note)}[step]
        return self._do(p, "REFUND_" + step.upper(), "refund", refund_id, note, fn)

    def refund_process(self, p, refund_id, reason, confirm=False):
        self._high_risk(p, "refunds.process", "REFUND_PROCESS", "refund", refund_id, reason, confirm)
        if not self.refund_processing_state()["enabled"]:
            auditlog.record(self.c, p, "REFUND_PROCESS", "refund", refund_id, "REFUSED", "refund policy pending: processing disabled", self.clock)
            raise RefusedError("refund processing is disabled: no owner-approved refund policy")
        tg = self._tg(p)
        r = self._do(p, "REFUND_PROCESS", "refund", refund_id, reason, lambda: self.admin_svc.refund_process(tg, refund_id))
        return r   # the status shown afterwards is whatever the backend recorded; the UI never sets COMPLETED

    # ------------------------------------------------------------------ content library
    def tools_list(self, p, q=None, category=None, verification=None, include_illustrative=False, sort="updated_at", page=1):
        self._need(p, "content.view")
        where, args = ["1=1"], []
        if not include_illustrative:
            where.append("is_illustrative=0")
        if q:
            where.append("(name LIKE ? ESCAPE '\\' OR slug LIKE ? ESCAPE '\\')"); like = "%" + re.sub(r"([%_\\])", r"\\\1", q.strip())[:60] + "%"; args += [like, like]
        if category:
            where.append("primary_category=?"); args.append(category)
        if verification:
            where.append("verification_status=?"); args.append(verification)
        order = {"updated_at": "updated_at DESC", "name": "name COLLATE NOCASE", "category": "primary_category, name"}.get(sort)
        if order is None:
            raise ValueError("unknown sort")
        w = " AND ".join(where)
        sql = (f"SELECT tool_id,name,primary_category,research_status,verification_status,editorial_status,is_illustrative,updated_at,"
               f"(SELECT count(*) FROM claim c WHERE c.tool_id=tool.tool_id AND c.state='VERIFIED') verified_claims,"
               f"(SELECT count(*) FROM claim c WHERE c.tool_id=tool.tool_id) total_claims FROM tool WHERE {w} ORDER BY {order}")
        return self._rows(sql, args, page, count_sql=f"SELECT count(*) FROM tool WHERE {w}")

    def tool_detail(self, p, tool_id):
        self._need(p, "content.view")
        t = self.c.execute("SELECT tool_id,name,slug,official_website_url,developer_name,primary_category,product_type,is_illustrative,research_status,verification_status,editorial_status,record_version,created_at,updated_at FROM tool WHERE tool_id=?", (tool_id,)).fetchone()
        if t is None:
            raise LookupError("no such tool")
        return {"tool": dict(t),
                "claims": [dict(r) for r in self.c.execute("SELECT claim_id,field_path,statement,state,evidence_level,verified_by,verified_at,expires_at,source_id,(SELECT count(*) FROM claim_evidence ce WHERE ce.claim_id=claim.claim_id) evidence_count FROM claim WHERE tool_id=? ORDER BY field_path,claim_id", (tool_id,))],
                "sources": [dict(r) for r in self.c.execute("SELECT source_id,source_type,publisher,url,reliability,verification_status,accessed_at FROM source WHERE tool_id=? ORDER BY source_id", (tool_id,))],
                "sessions": [dict(r) for r in self.c.execute("SELECT session_id,status,mode,operator,started_at,ended_at FROM research_session WHERE tool_id=? ORDER BY session_id DESC", (tool_id,))],
                "drafts": [dict(r) for r in self.c.execute("SELECT draft_id,template,version,status,authored_by,created_at FROM draft_version WHERE tool_id=? ORDER BY draft_id DESC", (tool_id,))],
                "status_history": [dict(r) for r in self.c.execute("SELECT e.at,e.claim_id,e.from_state,e.to_state,e.actor FROM verification_event e JOIN claim c USING(claim_id) WHERE c.tool_id=? ORDER BY e.event_id DESC LIMIT 50", (tool_id,))],
                "notes": [dict(r) for r in self.c.execute("SELECT n.note,n.created_at,a.username author FROM admin_note n JOIN admin_account a ON a.admin_id=n.author_id WHERE entity_type='tool' AND entity_id=? ORDER BY note_id DESC", (tool_id,))],
                "verification_actions": "Claims are verified only through the research engine's evidence workflow (aih CLI, human reviewer). The dashboard has no way to mark a claim VERIFIED."}

    def claims_list(self, p, state=None, page=1):
        self._need(p, "content.view")
        where, args = "1=1", []
        if state:
            if state not in ("PROPOSED", "VERIFIED", "UNKNOWN", "DISPUTED", "EXPIRED", "SUPERSEDED"):
                raise ValueError("unknown claim state")
            where, args = "c.state=?", [state]
        return self._rows(f"SELECT c.claim_id,c.tool_id,t.name tool_name,c.field_path,c.statement,c.state,c.evidence_level,t.is_illustrative FROM claim c JOIN tool t USING(tool_id) WHERE {where} ORDER BY c.claim_id DESC", args, page,
                          count_sql=f"SELECT count(*) FROM claim c WHERE {where}")

    # ------------------------------------------------------------------ editorial + publishing
    def editorial_queue(self, p, status=None, content_type=None, audience=None, since=None, until=None, scheduled_from=None, scheduled_to=None, page=1):
        self._need(p, "editorial.view")
        where, args = ["1=1"], []
        for col, val in (("status", status), ("content_type", content_type), ("audience", audience)):
            if val:
                where.append(f"{col}=?"); args.append(val)
        if since or until:
            s, u = analytics.period(since, until, self.clock, default_days=3650)
            where.append("created_at>=? AND created_at<?"); args += [s, u]
        if scheduled_from:
            where.append("scheduled_at>=?"); args.append(analytics.period(scheduled_from, None, self.clock)[0])
        if scheduled_to:
            where.append("scheduled_at<?"); args.append(analytics.period(scheduled_to, None, self.clock)[0])
        w = " AND ".join(where)
        buckets = [dict(r) for r in self.c.execute("SELECT status, count(*) n FROM pub_publication GROUP BY status ORDER BY status")]
        res = self._rows(f"SELECT publication_id,content_type,title,audience,content_version,status,approval_status,created_by,scheduled_at,created_at FROM pub_publication WHERE {w} ORDER BY publication_id DESC", args, page,
                         count_sql=f"SELECT count(*) FROM pub_publication WHERE {w}")
        res["buckets"] = buckets
        res["claims_needing_verification"] = self.c.execute("SELECT count(*) FROM claim WHERE state='PROPOSED' AND tool_id NOT IN (SELECT tool_id FROM tool WHERE is_illustrative=1)").fetchone()[0]
        res["open_corrections"] = self.c.execute("SELECT count(*) FROM pub_correction WHERE status='OPEN'").fetchone()[0]
        res["editors"] = "owner only (decision D6-13); assignment is not implemented because there is one editor"
        return res

    def publication_detail(self, p, publication_id):
        self._need(p, "publishing.view")
        row = self.c.execute("SELECT publication_id,content_type,title,body,audience,also_premium,content_version,approval_status,status,scheduled_at,published_at,created_by,created_at,updated_at FROM pub_publication WHERE publication_id=?", (publication_id,)).fetchone()
        if row is None:
            raise LookupError("no such publication")
        d = dict(row)
        d["approvals"] = [dict(r) for r in self.c.execute("SELECT approval_id,reviewer_id,approved_version,audience,status,approved_at,notes FROM pub_approval WHERE publication_id=? ORDER BY approval_id", (publication_id,))]
        d["targets"] = [dict(r) for r in self.c.execute("SELECT target_id,target_type,status,telegram_message_id,attempts,attempted_at,published_at,last_error FROM pub_target WHERE publication_id=? ORDER BY target_type", (publication_id,))]   # channel_id never selected
        d["jobs"] = [dict(r) for r in self.c.execute("SELECT job_id,status,attempts,max_attempts,scheduled_at,next_attempt_at,last_error FROM pub_job WHERE publication_id=? ORDER BY job_id", (publication_id,))]
        d["history"] = [dict(r) for r in self.c.execute("SELECT ts,actor_type,actor_id,event_type,metadata_json FROM pub_history WHERE publication_id=? ORDER BY history_id DESC LIMIT 60", (publication_id,))]
        d["corrections"] = [dict(r) for r in self.c.execute("SELECT correction_id,status,action,reason,created_at FROM pub_correction WHERE publication_id=?", (publication_id,))]
        d["outcome"] = self.outcome(d["targets"], d["status"])
        d["notes"] = [dict(r) for r in self.c.execute("SELECT n.note,n.created_at,a.username author FROM admin_note n JOIN admin_account a ON a.admin_id=n.author_id WHERE entity_type='publication' AND entity_id=? ORDER BY note_id DESC", (str(publication_id),))]
        d["publishing_enabled"] = bool(self.pub_cfg and self.pub_cfg.enabled)
        return d

    @staticmethod
    def outcome(targets, status):
        """Per-channel result, never a blended success: PARTIAL when only some targets are SENT."""
        if not targets:
            return "NO TARGETS YET"
        sts = {t["status"] for t in targets}
        if sts == {"SENT"}:
            return "ALL CHANNELS SENT"
        if "SENT" in sts:
            return "PARTIAL: " + ", ".join(f"{t['target_type']}={t['status']}" for t in targets)
        if "UNCERTAIN" in sts:
            return "UNCERTAIN: Telegram outcome unknown, reconcile before any retry"
        return "NOT PUBLISHED: " + ", ".join(f"{t['target_type']}={t['status']}" for t in targets)

    def publications_list(self, p, view="queue", page=1):
        self._need(p, "publishing.view")
        views = {"queue": "j.status='QUEUED'", "failed": "j.status IN ('FAILED','UNCERTAIN')", "cancelled": "j.status='CANCELLED'", "done": "j.status='DONE'"}
        if view == "history":
            return self._rows("SELECT publication_id,content_type,title,audience,status,published_at FROM pub_publication WHERE status IN ('PUBLISHED','PUBLISH_FAILED') ORDER BY COALESCE(published_at,updated_at) DESC", [], page)
        if view not in views:
            raise ValueError("unknown view")
        return self._rows(f"SELECT j.job_id,j.publication_id,j.status job_status,j.attempts,j.scheduled_at,j.next_attempt_at,j.last_error,pb.title,pb.audience,pb.status FROM pub_job j JOIN pub_publication pb USING(publication_id) WHERE {views[view]} ORDER BY j.job_id DESC", [], page)

    def _pub_actor(self, p):
        return self._tg(p)

    def pub_submit(self, p, publication_id):
        self._need(p, "editorial.edit", "PUB_SUBMIT", publication_id)
        tg = self._pub_actor(p)
        return self._do(p, "PUB_SUBMIT", "publication", publication_id, None, lambda: self.pub.submit_for_review(tg, publication_id))

    def pub_edit(self, p, publication_id, title=None, body=None):
        self._need(p, "editorial.edit", "PUB_EDIT", publication_id)
        tg = self._pub_actor(p)
        return self._do(p, "PUB_EDIT", "publication", publication_id, "edit creates a new version and invalidates approval", lambda: self.pub.edit(tg, publication_id, title=title, body=body))

    def pub_approve(self, p, publication_id, notes="", confirm=False):
        self._need(p, "editorial.approve", "PUB_APPROVE", publication_id)
        if not confirm:
            auditlog.record(self.c, p, "PUB_APPROVE", "publication", publication_id, "REFUSED", "confirmation required", self.clock)
            raise RefusedError("explicit confirmation required")
        tg = self._pub_actor(p)
        return self._do(p, "PUB_APPROVE", "publication", publication_id, notes, lambda: self.pub.approve(tg, publication_id, notes=notes))

    def pub_revoke(self, p, publication_id, reason, confirm=False):
        self._high_risk(p, "editorial.approve", "PUB_REVOKE", "publication", publication_id, reason, confirm)
        tg = self._pub_actor(p)
        return self._do(p, "PUB_REVOKE", "publication", publication_id, reason, lambda: self.pub.revoke_approval(tg, publication_id, reason))

    def pub_schedule(self, p, publication_id, when_utc, confirm=False):
        self._need(p, "publishing.manage", "PUB_SCHEDULE", publication_id)
        if not confirm:
            raise RefusedError("explicit confirmation required")
        tg = self._pub_actor(p)
        return self._do(p, "PUB_SCHEDULE", "publication", publication_id, when_utc, lambda: self.pub.schedule(tg, publication_id, when_utc))

    def pub_reschedule(self, p, publication_id, when_utc, confirm=False):
        self._need(p, "publishing.manage", "PUB_RESCHEDULE", publication_id)
        if not confirm:
            raise RefusedError("explicit confirmation required")
        tg = self._pub_actor(p)
        return self._do(p, "PUB_RESCHEDULE", "publication", publication_id, when_utc, lambda: self.pub.reschedule(tg, publication_id, when_utc))

    def pub_cancel_job(self, p, job_id, reason, confirm=False):
        self._high_risk(p, "publishing.manage", "PUB_CANCEL_JOB", "job", job_id, reason, confirm)
        tg = self._pub_actor(p)
        return self._do(p, "PUB_CANCEL_JOB", "job", job_id, reason, lambda: self.pub_admin.cancel_job(tg, job_id, reason))

    def pub_retry_job(self, p, job_id, confirm=False):
        self._need(p, "publishing.manage", "PUB_RETRY_JOB", job_id)
        if not confirm:
            raise RefusedError("explicit confirmation required")
        tg = self._pub_actor(p)
        return self._do(p, "PUB_RETRY_JOB", "job", job_id, None, lambda: self.pub_admin.retry_job(tg, job_id))   # only FAILED; UNCERTAIN is refused by the backend

    # ------------------------------------------------------------------ notes
    def add_note(self, p, entity_type, entity_id, note):
        self._need(p, "notes.add", "NOTE_ADD", entity_id)
        note = (note or "").strip()
        if entity_type not in ("user", "payment", "refund", "publication", "tool") or not 1 <= len(note) <= 1000:
            raise ValueError("invalid note")
        self.c.execute("INSERT INTO admin_note(entity_type,entity_id,author_id,note,created_at) VALUES(?,?,?,?,?)", (entity_type, str(entity_id), p.admin_id, _clean(note, 1000), iso(self.clock())))
        auditlog.record(self.c, p, "NOTE_ADD", entity_type, entity_id, "OK", None, self.clock)

    # ------------------------------------------------------------------ health / alerts
    def health_view(self, p):
        self._need(p, "health.view")
        comps = health.check(self.c, self.pub_cfg, self.clock)
        open_alerts = alerts.refresh(self.c, self.clock, self.pub_cfg, self.config_errors, db_ok=comps["Database"]["status"] != "DOWN")
        return {"components": comps, "alerts": open_alerts, "failed_jobs": health.failed_jobs(self.c)}

    def alert_ack(self, p, alert_id):
        self._need(p, "alerts.manage", "ALERT_ACK", alert_id)
        n = self.c.execute("UPDATE admin_alert SET status='ACKNOWLEDGED', acknowledged_by=? WHERE alert_id=? AND status='OPEN'", (p.admin_id, alert_id)).rowcount
        auditlog.record(self.c, p, "ALERT_ACK", "alert", alert_id, "OK" if n else "FAILED", None, self.clock)
        return bool(n)

    # ------------------------------------------------------------------ audit
    def audit_list(self, p, source=None, actor=None, action=None, entity_type=None, result=None, since=None, until=None, page=1):
        self._need(p, "audit.view")
        parts = [
            ("dashboard", "SELECT 'dashboard' source, audit_id id, ts, COALESCE(actor_role,'-')||':'||COALESCE(CAST(actor_admin_id AS TEXT),'-') actor, action, entity_type, COALESCE(entity_id,'') entity_id, result, COALESCE(reason,'') reason, metadata_json detail FROM admin_audit"),
            ("billing", "SELECT 'billing', audit_id, ts, actor_type||':'||COALESCE(actor_id,'-'), event_type, entity_type, COALESCE(entity_id,''), 'OK', '', metadata_json FROM billing_audit_event"),
            ("publishing", "SELECT 'publishing', history_id, ts, actor_type||':'||COALESCE(actor_id,'-'), event_type, 'publication', COALESCE(CAST(publication_id AS TEXT),''), 'OK', '', metadata_json FROM pub_history"),
            ("research", "SELECT 'research', audit_id, ts, actor, action, subject_type, subject_id, 'OK', '', detail_json FROM audit_event"),
        ]
        if source and source not in {k for k, _ in parts}:
            raise ValueError("unknown source")
        sel = [sql for k, sql in parts if not source or source == k]
        inner = " UNION ALL ".join(sel)
        where, args = ["1=1"], []
        if actor:
            where.append("actor LIKE ? ESCAPE '\\'"); args.append("%" + re.sub(r"([%_\\])", r"\\\1", actor.strip())[:40] + "%")
        for col, val in (("action", action), ("entity_type", entity_type), ("result", result)):
            if val:
                where.append(f"{col}=?"); args.append(val)
        if since or until:
            s, u = analytics.period(since, until, self.clock, default_days=3650)
            where.append("ts>=? AND ts<?"); args += [s, u]
        w = " AND ".join(where)
        res = self._rows(f"SELECT * FROM ({inner}) WHERE {w} ORDER BY ts DESC, id DESC", args, page)
        for row in res["rows"]:
            row["detail"] = self._redact_detail(row["detail"])
        return res

    @staticmethod
    def _redact_detail(raw):
        try:
            d = json.loads(raw or "{}")
        except ValueError:
            return "(unreadable)"
        if isinstance(d, dict):
            d = {k: v for k, v in d.items() if not any(f in k.lower() for f in _SENSITIVE_META)}
        return redact(json.dumps(d, sort_keys=True))[:400]

    # ------------------------------------------------------------------ settings / admins
    def settings_view(self, p):
        self._need(p, "settings.view")
        return {"dashboard": self.cfg.describe(), "publishing": self.pub_cfg.describe() if self.pub_cfg else None, "data_origin": self.origin(), "data_origins": DATA_ORIGINS,
                "refund_processing": self.refund_processing_state(), "config_errors": list(self.config_errors),
                "history": [dict(r) for r in self.c.execute("SELECT ts,actor_role,action,result,reason FROM admin_audit WHERE action IN ('SET_DATA_ORIGIN','ADMIN_CREATE','ADMIN_ROLE_CHANGE','ADMIN_STATUS','ADMIN_PASSWORD_RESET') ORDER BY audit_id DESC LIMIT 30")],
                "admins": self.admins_list(p) if rbac.allowed(p.role, "admins.manage") else None}

    def set_data_origin(self, p, origin, reason, confirm=False):
        self._high_risk(p, "settings.change", "SET_DATA_ORIGIN", "setting", "data_origin", reason, confirm)
        if origin not in DATA_ORIGINS or origin == "UNSET":
            raise ValueError("origin must be one of PRODUCTION, OFFLINE_TEST, SYNTHETIC")
        def fn():
            self.c.execute("UPDATE admin_meta SET value=? WHERE key='data_origin'", (origin,))
        return self._do(p, "SET_DATA_ORIGIN", "setting", "data_origin", reason, fn, origin=origin)

    def admins_list(self, p):
        self._need(p, "admins.manage")
        return [dict(r) for r in self.c.execute("SELECT admin_id,username,role,telegram_user_id,status,created_at,last_login_at FROM admin_account ORDER BY admin_id")]

    def admin_create(self, p, username, role, telegram_user_id, reason, confirm=False):
        self._high_risk(p, "admins.manage", "ADMIN_CREATE", "admin_account", username, reason, confirm)
        import secrets
        pw = secrets.token_urlsafe(18)
        def fn():
            return self.auth._insert(username, pw, role, telegram_user_id, p.admin_id)
        aid = self._do(p, "ADMIN_CREATE", "admin_account", username, reason, fn, role=role)
        return aid, pw       # the temporary password is returned exactly once and only its hash is stored

    def admin_change_role(self, p, admin_id, new_role, reason, confirm=False):
        self._high_risk(p, "admins.manage", "ADMIN_ROLE_CHANGE", "admin_account", admin_id, reason, confirm)
        if admin_id == p.admin_id:
            auditlog.record(self.c, p, "ADMIN_ROLE_CHANGE", "admin_account", admin_id, "REFUSED", "self role change", self.clock)
            raise RefusedError("an administrator cannot change their own role")
        if new_role not in rbac.ROLES:
            raise ValueError("unknown role")
        def fn():
            t = self.c.execute("SELECT * FROM admin_account WHERE admin_id=?", (admin_id,)).fetchone()
            if t is None:
                raise LookupError("no such administrator")
            if t["role"] == "OWNER" and new_role != "OWNER" and self.auth._count_owners() <= 1:
                raise RefusedError("cannot demote the last OWNER")
            now = iso(self.clock())
            self.c.execute("UPDATE admin_account SET role=? WHERE admin_id=?", (new_role, admin_id))
            self.c.execute("INSERT INTO admin_role_history(admin_id,old_role,new_role,assigned_by,assigned_at,reason) VALUES(?,?,?,?,?,?)", (admin_id, t["role"], new_role, p.admin_id, now, reason[:300]))
            self.auth.revoke_all(admin_id)      # force re-login so the new role applies to a fresh session
        return self._do(p, "ADMIN_ROLE_CHANGE", "admin_account", admin_id, reason, fn, new_role=new_role)

    def admin_set_status(self, p, admin_id, status, reason, confirm=False):
        self._high_risk(p, "admins.manage", "ADMIN_STATUS", "admin_account", admin_id, reason, confirm)
        if admin_id == p.admin_id:
            raise RefusedError("an administrator cannot change their own status")
        if status not in ("ACTIVE", "DISABLED"):
            raise ValueError("status must be ACTIVE or DISABLED")
        def fn():
            t = self.c.execute("SELECT role FROM admin_account WHERE admin_id=?", (admin_id,)).fetchone()
            if t is None:
                raise LookupError("no such administrator")
            if status == "DISABLED" and t["role"] == "OWNER" and self.auth._count_owners() <= 1:
                raise RefusedError("cannot disable the last OWNER")
            self.c.execute("UPDATE admin_account SET status=? WHERE admin_id=?", (status, admin_id))
            if status == "DISABLED":
                self.auth.revoke_all(admin_id)
        return self._do(p, "ADMIN_STATUS", "admin_account", admin_id, reason, fn, status=status)

    def admin_reset_password(self, p, admin_id, reason, confirm=False):
        self._high_risk(p, "admins.manage", "ADMIN_PASSWORD_RESET", "admin_account", admin_id, reason, confirm)
        import secrets
        if admin_id == p.admin_id:
            raise RefusedError("use the CLI to change your own password")
        pw = secrets.token_urlsafe(18)
        def fn():
            if self.c.execute("UPDATE admin_account SET password_hash=? WHERE admin_id=?", (hash_password(pw), admin_id)).rowcount == 0:
                raise LookupError("no such administrator")
            self.auth.revoke_all(admin_id)
        self._do(p, "ADMIN_PASSWORD_RESET", "admin_account", admin_id, reason, fn)
        return pw

    # ------------------------------------------------------------------ exports
    EXPORTS = {
        "users": ("export.users", "SELECT user_id, status account_status, onboarded, first_seen_at first_seen_utc, last_seen_at last_seen_utc FROM bot_user WHERE first_seen_at>=? AND first_seen_at<? ORDER BY user_id"),
        "memberships": ("export.memberships", "SELECT membership_id,user_id,plan_id,status,source,starts_at starts_utc,expires_at expires_utc,cancelled_at cancelled_utc,created_at created_utc FROM billing_membership WHERE created_at>=? AND created_at<? ORDER BY membership_id"),
        "payments": ("export.payments", "SELECT payment_id,internal_reference,user_id,plan_id,currency,total_amount,received_amount,status,created_at created_utc,paid_at paid_utc FROM billing_payment WHERE created_at>=? AND created_at<? ORDER BY payment_id"),
        "refunds": ("export.refunds", "SELECT refund_id,payment_id,status,requested_at requested_utc,completed_at completed_utc FROM billing_refund WHERE requested_at>=? AND requested_at<? ORDER BY refund_id"),
        "publications": ("export.publications", "SELECT publication_id,content_type,title,audience,content_version,approval_status,status,scheduled_at scheduled_utc,published_at published_utc,created_at created_utc FROM pub_publication WHERE created_at>=? AND created_at<? ORDER BY publication_id"),
        "content": ("export.content", "SELECT tool_id,name,primary_category,research_status,verification_status,editorial_status,is_illustrative,created_at created_utc,updated_at updated_utc FROM tool WHERE created_at>=? AND created_at<? ORDER BY tool_id"),
        "audit": ("export.audit", "SELECT audit_id,ts ts_utc,actor_admin_id,actor_role,action,entity_type,entity_id,result,reason FROM admin_audit WHERE ts>=? AND ts<? ORDER BY audit_id"),
    }

    def export(self, p, kind, fmt="csv", since=None, until=None):
        if kind == "analytics":
            perm = "export.analytics"
        elif kind in self.EXPORTS:
            perm = self.EXPORTS[kind][0]
        else:
            raise ValueError("unknown export")
        self._need(p, perm, "EXPORT", kind)
        if fmt not in ("csv", "json"):
            raise ValueError("format must be csv or json")
        s, u = analytics.period(since, until, self.clock, default_days=3650)
        origin = self.origin()
        if kind == "analytics":
            snap = analytics.snapshot(self.c, s, u, self.clock, include_financial=rbac.allowed(p.role, "analytics.finance"))
            body = json.dumps(snap, indent=2).encode()
            auditlog.record(self.c, p, "EXPORT", "export", kind, "OK", None, self.clock, format="json", rows=0)
            return f"aih-analytics-{s[:10]}_{u[:10]}.json", "application/json", body, False
        limit = self.cfg.export_max_rows
        rows = [dict(r) for r in self.c.execute(self.EXPORTS[kind][1] + " LIMIT ?", (s, u, limit + 1))]
        truncated = len(rows) > limit
        rows = rows[:limit]
        cols = list(rows[0].keys()) if rows else [d[0] for d in self.c.execute(self.EXPORTS[kind][1] + " LIMIT 0", (s, u)).description]
        auditlog.record(self.c, p, "EXPORT", "export", kind, "OK", None, self.clock, format=fmt, rows=len(rows), truncated=truncated, since=s, until=u)
        if fmt == "csv":
            return f"aih-{kind}-{s[:10]}_{u[:10]}.csv", "text/csv; charset=utf-8", exports.to_csv(cols, rows), truncated
        return f"aih-{kind}-{s[:10]}_{u[:10]}.json", "application/json", exports.to_json(kind, cols, rows, s, u, truncated, origin), truncated
