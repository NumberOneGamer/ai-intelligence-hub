"""Analytics calculations. Read-only SQL over the authoritative tables. Payment and membership records are the only
source of financial and entitlement truth; bot_event is never used for money. Every value returns through _m() so it
carries its status (OK / NO_DATA / UNAVAILABLE) and is checked against the metric dictionary."""
import datetime as dt
from . import _deps  # noqa: F401
from .db import data_origin
from .metrics import METRICS
from aihbot.timeutil import iso, parse, utcnow

ENTITLED = ("ACTIVE", "EXPIRING_SOON", "CANCELLED")
CONFIRMED = ("PAID", "REFUNDED")


class PeriodError(ValueError):
    pass


def period(since=None, until=None, clock=utcnow, default_days=30):
    """UTC half-open period [since, until). Accepts YYYY-MM-DD or full UTC ISO strings."""
    def p(v):
        if v is None or v == "":
            return None
        v = str(v)
        try:
            if len(v) == 10:
                return dt.datetime.strptime(v, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
            return parse(v)
        except ValueError:
            raise PeriodError("dates must be YYYY-MM-DD or YYYY-MM-DDTHH:MM:SSZ (UTC)")
    u = p(until) or clock()
    s = p(since) or (u - dt.timedelta(days=default_days))
    if s >= u:
        raise PeriodError("since must be before until")
    if (u - s).days > 3660:
        raise PeriodError("period too long (max 10 years)")
    return iso(s), iso(u)


def _m(c, mid, value, status="OK", note=None):
    assert mid in METRICS, f"metric {mid} missing from dictionary"
    return {"id": mid, "label": METRICS[mid]["name"], "value": value, "unit": METRICS[mid]["unit"], "status": status, "note": note}


def _one(c, sql, args=()):
    return c.execute(sql, args).fetchone()[0]


def _ratio(c, mid, num, den, note=None):
    if not den:
        return _m(c, mid, None, "NO_DATA", note or "no data in scope")
    return _m(c, mid, round(num / den, 4))


def now_iso(clock):
    return iso(clock())


# ---------------- platform ----------------
def platform(c, since, until, clock=utcnow):
    u = parse(until)
    def win(days):
        return _one(c, "SELECT count(*) FROM bot_user WHERE last_seen_at>=? AND last_seen_at<?", (iso(u - dt.timedelta(days=days)), until))
    return [
        _m(c, "users_total", _one(c, "SELECT count(*) FROM bot_user")),
        _m(c, "users_new", _one(c, "SELECT count(*) FROM bot_user WHERE first_seen_at>=? AND first_seen_at<?", (since, until))),
        _m(c, "users_active", _one(c, "SELECT count(*) FROM bot_user WHERE last_seen_at>=? AND last_seen_at<?", (since, until))),
        _m(c, "users_dau", win(1)), _m(c, "users_wau", win(7)), _m(c, "users_mau", win(30)),
    ]


# ---------------- membership ----------------
def _active_where():
    return "status IN ('ACTIVE','EXPIRING_SOON','CANCELLED') AND expires_at > ?"


def membership(c, since, until, clock=utcnow):
    now = now_iso(clock)
    soon = iso(clock() + dt.timedelta(days=7))
    act = _one(c, f"SELECT count(*) FROM billing_membership WHERE {_active_where()}", (now,))
    paid = _one(c, f"SELECT count(*) FROM billing_membership WHERE {_active_where()} AND source='PAYMENT'", (now,))
    granted = _one(c, f"SELECT count(*) FROM billing_membership WHERE {_active_where()} AND source='ADMIN_GRANT'", (now,))
    expiring = _one(c, f"SELECT count(*) FROM billing_membership WHERE {_active_where()} AND expires_at<=?", (now, soon))
    expired = _one(c, "SELECT count(*) FROM billing_membership WHERE status='EXPIRED' OR (status IN ('ACTIVE','EXPIRING_SOON','CANCELLED') AND expires_at<=?)", (now,))
    cancelled = _one(c, "SELECT count(*) FROM billing_membership WHERE status='CANCELLED'")
    new = _one(c, "SELECT count(*) FROM billing_membership WHERE created_at>=? AND created_at<? AND starts_at IS NOT NULL", (since, until))
    renew = _one(c, "SELECT count(*) FROM billing_payment p WHERE p.status IN ('PAID','REFUNDED') AND p.paid_at>=? AND p.paid_at<? AND EXISTS "
                    "(SELECT 1 FROM billing_payment q WHERE q.user_id=p.user_id AND q.status IN ('PAID','REFUNDED') AND q.paid_at<p.paid_at)", (since, until))
    return [_m(c, "mem_active", act), _m(c, "mem_active_paid", paid), _m(c, "mem_active_granted", granted), _m(c, "mem_expiring", expiring),
            _m(c, "mem_expired", expired), _m(c, "mem_cancelled", cancelled), _m(c, "mem_new", new), _m(c, "mem_renewals", renew)]


# ---------------- financial (Stars) ----------------
def financial(c, since, until, clock=utcnow):
    n, gross = c.execute("SELECT count(*), COALESCE(sum(COALESCE(received_amount,total_amount)),0) FROM billing_payment WHERE status IN ('PAID','REFUNDED') AND paid_at>=? AND paid_at<?", (since, until)).fetchone()
    rn, rst = c.execute("SELECT count(*), COALESCE(sum(p.total_amount),0) FROM billing_refund r JOIN billing_payment p USING(payment_id) WHERE r.status='COMPLETED' AND r.completed_at>=? AND r.completed_at<?", (since, until)).fetchone()
    failed = _one(c, "SELECT count(*) FROM billing_payment WHERE status IN ('EXPIRED','CANCELLED') AND created_at>=? AND created_at<?", (since, until))
    pending = _one(c, "SELECT count(*) FROM billing_payment WHERE status='PENDING' AND expires_at>?", (now_iso(clock),))
    review = _one(c, "SELECT count(*) FROM billing_payment WHERE status='REVIEW'")
    perr = _one(c, "SELECT count(*) FROM billing_audit_event WHERE event_type='PAYMENT_PROCESSING_ERROR' AND ts>=? AND ts<?", (since, until))
    openr = _one(c, "SELECT count(*) FROM billing_refund WHERE status IN ('REQUESTED','UNDER_REVIEW','APPROVED','PROCESSING','FAILED')")
    amb = _one(c, "SELECT count(*) FROM billing_refund WHERE status='PROCESSING'")
    return [_m(c, "pay_confirmed", n), _m(c, "stars_gross", gross), _m(c, "refunds_confirmed", rn), _m(c, "stars_refunded", rst),
            _m(c, "stars_net", gross - rst), _m(c, "pay_failed", failed), _m(c, "pay_pending", pending), _m(c, "pay_review", review),
            _m(c, "pay_processing_errors", perr),
            _m(c, "pay_avg", round(gross / n, 2) if n else None, "OK" if n else "NO_DATA", None if n else "no confirmed payments"),
            _m(c, "refund_open", openr), _m(c, "refund_ambiguous", amb)]


# ---------------- research ----------------
def research(c, since=None, until=None, category=None):
    cat, args = ("", ())
    if category:
        cat, args = " AND primary_category=?", (category,)
    ill = "(SELECT tool_id FROM tool WHERE is_illustrative=1)"
    def cl(state):
        return _one(c, f"SELECT count(*) FROM claim WHERE state=? AND tool_id NOT IN {ill}", (state,))
    tools = _one(c, f"SELECT count(*) FROM tool WHERE is_illustrative=0{cat}", args)
    done = _one(c, f"SELECT count(*) FROM tool WHERE is_illustrative=0 AND research_status='COMPLETE'{cat}", args)
    return [
        _m(c, "research_tools", tools), _m(c, "research_tools_illustrative", _one(c, "SELECT count(*) FROM tool WHERE is_illustrative=1")),
        _m(c, "claims_verified", cl("VERIFIED")), _m(c, "claims_proposed", cl("PROPOSED")), _m(c, "claims_unknown", cl("UNKNOWN")),
        _m(c, "claims_disputed", cl("DISPUTED")),
        _m(c, "claims_expired", _one(c, f"SELECT count(*) FROM claim WHERE state IN ('EXPIRED','SUPERSEDED') AND tool_id NOT IN {ill}")),
        _m(c, "sources_total", _one(c, f"SELECT count(*) FROM source WHERE tool_id IS NULL OR tool_id NOT IN {ill}")),
        _m(c, "research_sessions", _one(c, "SELECT count(*) FROM research_session")),
        _m(c, "drafts_created", _one(c, "SELECT count(*) FROM draft_version")),
        _ratio(c, "eval_completion", done, tools),
    ]


def research_breakdowns(c, category=None):
    cat, args = ("", ())
    if category:
        cat, args = " AND primary_category=?", (category,)
    return {
        "tools_by_category": [dict(r) for r in c.execute(f"SELECT primary_category label, count(*) n FROM tool WHERE is_illustrative=0{cat} GROUP BY 1 ORDER BY 2 DESC, 1", args)],
        "sources_by_type": [dict(r) for r in c.execute("SELECT source_type label, count(*) n FROM source WHERE tool_id IS NULL OR tool_id NOT IN (SELECT tool_id FROM tool WHERE is_illustrative=1) GROUP BY 1 ORDER BY 2 DESC, 1")],
        "claims_by_state": [dict(r) for r in c.execute("SELECT state label, count(*) n FROM claim WHERE tool_id NOT IN (SELECT tool_id FROM tool WHERE is_illustrative=1) GROUP BY 1 ORDER BY 1")],
        "tools_by_verification": [dict(r) for r in c.execute(f"SELECT verification_status label, count(*) n FROM tool WHERE is_illustrative=0{cat} GROUP BY 1 ORDER BY 1", args)],
    }


# ---------------- content / publishing ----------------
def content(c, since=None, until=None):
    def st(*s):
        return _one(c, f"SELECT count(*) FROM pub_publication WHERE status IN ({','.join('?' * len(s))})", s)
    pub = st("PUBLISHED")
    corr = _one(c, "SELECT count(*) FROM pub_correction")
    return [_m(c, "pub_pending_review", st("EDITORIAL_REVIEW")), _m(c, "pub_approved", st("APPROVED")), _m(c, "pub_scheduled", st("SCHEDULED", "QUEUED")),
            _m(c, "pub_published", pub), _m(c, "pub_failed", st("PUBLISH_FAILED")), _m(c, "pub_approvals", _one(c, "SELECT count(*) FROM pub_approval")),
            _ratio(c, "pub_correction_rate", corr, pub, "no published posts")]


# ---------------- business ----------------
def business(c, since, until, clock=utcnow):
    out = []
    conf = _one(c, "SELECT count(*) FROM billing_payment WHERE status IN ('PAID','REFUNDED') AND created_at>=? AND created_at<?", (since, until))
    conc = _one(c, "SELECT count(*) FROM billing_payment WHERE status IN ('PAID','REFUNDED','EXPIRED','CANCELLED','REVIEW') AND created_at>=? AND created_at<?", (since, until))
    out.append(_ratio(c, "pay_success_rate", conf, conc, "no concluded invoices in the period"))
    rcomp = _one(c, "SELECT count(*) FROM billing_refund r JOIN billing_payment p USING(payment_id) WHERE r.status='COMPLETED' AND p.created_at>=? AND p.created_at<?", (since, until))
    out.append(_ratio(c, "refund_rate", rcomp, conf, "no confirmed payments in the period"))
    started = _one(c, "SELECT count(*) FROM billing_membership WHERE starts_at IS NOT NULL")
    canc = _one(c, "SELECT count(*) FROM billing_membership WHERE cancelled_at IS NOT NULL")
    out.append(_ratio(c, "cancel_rate", canc, started, "no memberships have started"))
    now = now_iso(clock)
    elig = c.execute("SELECT user_id, count(*) n, min(paid_at) first_paid, min(duration_days) d FROM billing_payment WHERE status IN ('PAID','REFUNDED') GROUP BY user_id").fetchall()
    el = [r for r in elig if iso(parse(r["first_paid"]) + dt.timedelta(days=r["d"])) <= now]
    out.append(_ratio(c, "renewal_rate", sum(1 for r in el if r["n"] >= 2), len(el), "no user has completed a first paid period yet"))
    out.append(_m(c, "mem_duration", duration_distribution(c)))
    return out


def duration_distribution(c):
    buckets = {}
    for r in c.execute("SELECT starts_at, expires_at, source FROM billing_membership WHERE starts_at IS NOT NULL AND expires_at IS NOT NULL"):
        days = (parse(r["expires_at"]) - parse(r["starts_at"])).days
        b = f"{(days // 30) * 30}-{(days // 30) * 30 + 29} days"
        buckets.setdefault(b, {"PAYMENT": 0, "ADMIN_GRANT": 0})[r["source"]] += 1
    return [{"bucket": k, "paid": v["PAYMENT"], "admin_grant": v["ADMIN_GRANT"]} for k, v in sorted(buckets.items(), key=lambda kv: int(kv[0].split("-")[0]))]


def cohorts(c):
    rows = c.execute("SELECT user_id, count(*) n, min(paid_at) first_paid FROM billing_payment WHERE status IN ('PAID','REFUNDED') GROUP BY user_id").fetchall()
    if not rows:
        return _m(c, "cohorts", None, "NO_DATA", "no confirmed payments: cohort analysis needs history")
    by = {}
    for r in rows:
        k = r["first_paid"][:7]
        b = by.setdefault(k, {"cohort_month_utc": k, "users": 0, "renewed": 0})
        b["users"] += 1
        b["renewed"] += 1 if r["n"] >= 2 else 0
    return _m(c, "cohorts", [by[k] for k in sorted(by)], "OK", "paid-membership cohorts only; small cohorts are not statistically meaningful")


def funnel(c, since, until):
    q = lambda sql: _one(c, sql, (since, until))
    steps = [
        ("Bot started", None, "UNAVAILABLE: bot analytics events are anonymised counts and cannot be linked to payers"),
        ("Premium page viewed", None, "UNAVAILABLE: no such event is recorded per user"),
        ("Checkout initiated (invoice created)", q("SELECT count(*) FROM billing_payment WHERE created_at>=? AND created_at<?"), None),
        ("Pre-checkout approved", q("SELECT count(*) FROM billing_payment WHERE precheckout_ok_at IS NOT NULL AND created_at>=? AND created_at<?"), None),
        ("Payment confirmed", q("SELECT count(*) FROM billing_payment WHERE status IN ('PAID','REFUNDED') AND created_at>=? AND created_at<?"), None),
        ("Membership activated (users)", q("SELECT count(DISTINCT m.user_id) FROM billing_membership m JOIN billing_payment p ON p.user_id=m.user_id WHERE p.status IN ('PAID','REFUNDED') AND m.starts_at IS NOT NULL AND p.created_at>=? AND p.created_at<?"), None),
        ("Premium access provisioned (users)", q("SELECT count(DISTINCT a.user_id) FROM billing_access_provisioning a JOIN billing_payment p ON p.user_id=a.user_id WHERE a.status IN ('LINK_ISSUED','JOINED') AND p.created_at>=? AND p.created_at<?"), None),
    ]
    rows, prev = [], None
    for name, n, note in steps:
        rate = None if (n is None or prev in (None, 0)) else round(n / prev, 4)
        rows.append({"step": name, "count": n, "rate_from_previous": rate, "note": note})
        prev = n if n is not None else prev
    return _m(c, "funnel", rows, "OK" if any(r["count"] for r in rows) else "NO_DATA", "from invoice creation onward only")


# ---------------- channels ----------------
def channels(c, since, until):
    per = [dict(r) for r in c.execute("SELECT target_type label, count(*) n FROM pub_target WHERE status='SENT' GROUP BY 1 ORDER BY 1")]
    sent = _one(c, "SELECT count(*) FROM pub_target WHERE status='SENT'")
    bad = _one(c, "SELECT count(*) FROM pub_target WHERE status IN ('FAILED','UNCERTAIN')")
    freq = [dict(r) for r in c.execute("SELECT substr(published_at,1,10) day, count(*) n FROM pub_publication WHERE published_at>=? AND published_at<? GROUP BY 1 ORDER BY 1", (since, until))]
    return [_m(c, "chan_published", per, "OK" if per else "NO_DATA"),
            _ratio(c, "chan_success_rate", sent, sent + bad, "no concluded publication targets"),
            _m(c, "chan_frequency", freq, "OK" if freq else "NO_DATA"),
            _m(c, "chan_subscribers", None, "UNAVAILABLE", "no subscriber snapshots are recorded; not collected by any component"),
            _m(c, "chan_engagement", None, "UNAVAILABLE", "Telegram does not expose channel statistics to bots")]


def snapshot(c, since, until, clock=utcnow, include_financial=True):
    """Everything the analytics page and the analytics export show."""
    d = {"period": {"since_utc": since, "until_utc": until, "timezone": "UTC"}, "data_origin": data_origin(c),
         "platform": platform(c, since, until, clock), "membership": membership(c, since, until, clock),
         "research": research(c), "content": content(c), "channels": channels(c, since, until)}
    if include_financial:
        d["financial"] = financial(c, since, until, clock)
        d["business"] = business(c, since, until, clock) + [cohorts(c), funnel(c, since, until)]
    return d
