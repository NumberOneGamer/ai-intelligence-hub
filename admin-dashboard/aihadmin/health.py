"""System health (brief 15). A component is HEALTHY only with positive evidence from a meaningful check; a running
process is never enough. No evidence means UNKNOWN. A component that is not implemented is NOT_CONFIGURED.
Heartbeats (admin_heartbeat) are the evidence for out-of-process workers. In Phase 7 NO worker writes heartbeats, so
the bot, publishing worker and expiration job report UNKNOWN unless a heartbeat exists (record_heartbeat is provided)."""
import datetime as dt
from . import _deps  # noqa: F401
from aihbot.timeutil import iso, parse, utcnow

STATUSES = ("HEALTHY", "DEGRADED", "DOWN", "UNKNOWN", "NOT_CONFIGURED")


def record_heartbeat(conn, component, ok=True, error=None, expected_interval_seconds=None, clock=utcnow):
    now = iso(clock())
    conn.execute("INSERT INTO admin_heartbeat(component,last_ok_at,last_error_at,last_error,error_count,expected_interval_seconds,updated_at) VALUES(?,?,?,?,?,?,?) "
                 "ON CONFLICT(component) DO UPDATE SET last_ok_at=COALESCE(excluded.last_ok_at,last_ok_at), last_error_at=COALESCE(excluded.last_error_at,last_error_at), "
                 "last_error=COALESCE(excluded.last_error,last_error), error_count=error_count+excluded.error_count, "
                 "expected_interval_seconds=COALESCE(excluded.expected_interval_seconds,expected_interval_seconds), updated_at=excluded.updated_at",
                 (component, now if ok else None, None if ok else now, None if ok else str(error or "error")[:200], 0 if ok else 1, expected_interval_seconds, now))


def _hb(c, component, clock):
    r = c.execute("SELECT * FROM admin_heartbeat WHERE component=?", (component,)).fetchone()
    if r is None:
        return {"status": "UNKNOWN", "detail": "no heartbeat has ever been recorded by this component", "last_ok": None, "last_error": None, "errors": 0, "checked": iso(clock())}
    status, detail = "HEALTHY", "heartbeat recent"
    interval = r["expected_interval_seconds"] or 300
    if r["last_ok_at"] is None or (clock() - parse(r["last_ok_at"])).total_seconds() > interval * 3:
        status, detail = "DOWN", f"no successful heartbeat within {interval * 3}s"
    elif r["last_error_at"] and r["last_error_at"] >= r["last_ok_at"]:
        status, detail = "DEGRADED", "latest heartbeat was an error"
    return {"status": status, "detail": detail, "last_ok": r["last_ok_at"], "last_error": r["last_error"], "errors": r["error_count"], "checked": iso(clock())}


def _comp(status, detail, last_ok=None, last_error=None, errors=0, clock=utcnow, depends=None):
    return {"status": status, "detail": detail, "last_ok": last_ok, "last_error": last_error, "errors": errors, "checked": iso(clock()), "depends_on": depends or []}


def check(conn, pub_cfg=None, clock=utcnow):
    now, now_s = clock(), iso(clock())
    out = {}
    # database: a real read plus integrity and expected tables
    try:
        conn.execute("SELECT 1").fetchone()
        ic = conn.execute("PRAGMA quick_check").fetchone()[0]
        need = {"bot_user", "billing_payment", "pub_publication", "tool", "admin_account"}
        have = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        missing = sorted(need - have)
        if ic != "ok" or missing:
            out["Database"] = _comp("DEGRADED", f"integrity={ic}; missing tables={missing}", clock=clock)
        else:
            out["Database"] = _comp("HEALTHY", "read ok, integrity quick_check ok, expected tables present", last_ok=now_s, clock=clock)
    except Exception as e:  # noqa: BLE001
        out["Database"] = _comp("DOWN", f"database error: {type(e).__name__}", last_error=type(e).__name__, errors=1, clock=clock)
        return out

    q = lambda sql, a=(): conn.execute(sql, a).fetchone()[0]
    hb = _hb(conn, "bot", clock)
    out["Telegram bot"] = {**hb, "depends_on": ["Database"]}
    # research engine: tables readable; last log time; failed extraction ratio is not a health signal
    try:
        last = conn.execute("SELECT max(ts) FROM research_log").fetchone()[0]
        n = q("SELECT count(*) FROM tool")
        out["Research Engine"] = _comp("HEALTHY" if n else "UNKNOWN", f"{n} tool record(s) readable" if n else "no research data yet: nothing to check", last_ok=last, clock=clock, depends=["Database"])
    except Exception as e:  # noqa: BLE001
        out["Research Engine"] = _comp("DOWN", type(e).__name__, clock=clock)
    # payment processing: evidence is the absence of recent failure events plus the review queue
    review = q("SELECT count(*) FROM billing_payment WHERE status='REVIEW'")
    since = iso(now - dt.timedelta(hours=24))
    perr = q("SELECT count(*) FROM billing_audit_event WHERE event_type IN ('PAYMENT_PROCESSING_ERROR','PAYMENT_UNMATCHED','PAYMENT_REVIEW') AND ts>=?", (since,))
    last_paid = conn.execute("SELECT max(paid_at) FROM billing_payment WHERE status IN ('PAID','REFUNDED')").fetchone()[0]
    nrows = q("SELECT count(*) FROM billing_payment")
    if review or perr:
        out["Payment processing"] = _comp("DEGRADED", f"{review} payment(s) in REVIEW, {perr} processing problem event(s) in 24h", last_ok=last_paid, errors=perr, clock=clock, depends=["Database"])
    elif nrows == 0:
        out["Payment processing"] = _comp("UNKNOWN", "no payment has ever been processed: nothing proves the live path works", clock=clock, depends=["Database", "Telegram bot"])
    else:
        out["Payment processing"] = _comp("HEALTHY", "no processing problems in 24h and no unresolved receipts (does not prove live Telegram connectivity)", last_ok=last_paid, clock=clock, depends=["Database"])
    # expiration processing: overdue rows are positive evidence of a failing/stalled job
    overdue = q("SELECT count(*) FROM billing_membership WHERE status IN ('ACTIVE','EXPIRING_SOON','CANCELLED') AND expires_at<?", (iso(now - dt.timedelta(minutes=15)),))
    hbx = _hb(conn, "expiration_worker", clock)
    if overdue:
        out["Membership expiration"] = _comp("DEGRADED", f"{overdue} membership(s) past expiry still in an entitled state", errors=overdue, last_ok=hbx["last_ok"], clock=clock, depends=["Database"])
    else:
        out["Membership expiration"] = {**hbx, "depends_on": ["Database"]}
    # premium access provisioning
    pf = q("SELECT count(*) FROM billing_access_provisioning WHERE status='FAILED'")
    ob = q("SELECT count(*) FROM billing_outbox WHERE status='FAILED'")
    ok_prov = conn.execute("SELECT max(provisioned_at) FROM billing_access_provisioning WHERE provisioned_at IS NOT NULL").fetchone()[0]
    if pf or ob:
        out["Premium access provisioning"] = _comp("DEGRADED", f"{pf} failed provisioning row(s), {ob} failed outbox item(s)", last_ok=ok_prov, errors=pf + ob, clock=clock, depends=["Telegram bot"])
    else:
        out["Premium access provisioning"] = _comp("UNKNOWN" if ok_prov is None else "HEALTHY", "no failures recorded" + ("" if ok_prov else "; nothing has ever been provisioned"), last_ok=ok_prov, clock=clock, depends=["Telegram bot"])
    # publishing worker / scheduler / outbox
    stale = q("SELECT count(*) FROM pub_job WHERE status='RUNNING' AND last_attempt_at<?", (iso(now - dt.timedelta(seconds=(pub_cfg.stale_job_seconds if pub_cfg else 600))),))
    late = q("SELECT count(*) FROM pub_job WHERE status='QUEUED' AND next_attempt_at<?", (iso(now - dt.timedelta(minutes=5)),))
    jf = q("SELECT count(*) FROM pub_job WHERE status IN ('FAILED','UNCERTAIN')")
    last_done = conn.execute("SELECT max(completed_at) FROM pub_job WHERE status='DONE'").fetchone()[0]
    enabled = bool(pub_cfg and pub_cfg.enabled)
    hbw = _hb(conn, "publishing_worker", clock)
    if not enabled:
        out["Publishing worker"] = _comp("NOT_CONFIGURED", "production publishing switch (AIH_PUB_ENABLED) is off", clock=clock)
    elif stale or late or jf:
        out["Publishing worker"] = _comp("DEGRADED", f"{stale} stale RUNNING, {late} overdue QUEUED, {jf} FAILED/UNCERTAIN job(s)", last_ok=last_done, errors=stale + late + jf, clock=clock, depends=["Database", "Telegram bot"])
    else:
        out["Publishing worker"] = {**hbw, "last_ok": hbw["last_ok"] or last_done, "depends_on": ["Database", "Telegram bot"]}
    out["Scheduler"] = (_comp("DEGRADED", f"{late} scheduled job(s) overdue by more than 5 minutes", errors=late, clock=clock, depends=["Publishing worker"]) if late
                        else _comp("NOT_CONFIGURED" if not enabled else "UNKNOWN", "publishing is off" if not enabled else "no overdue jobs, but no scheduler heartbeat exists", clock=clock, depends=["Publishing worker"]))
    pob = q("SELECT count(*) FROM billing_outbox WHERE status='PENDING' AND attempts>0")
    if ob or pob:
        out["Outbox"] = _comp("DEGRADED", f"{ob} failed, {pob} retrying", errors=ob + pob, clock=clock, depends=["Database"])
    elif q("SELECT count(*) FROM billing_outbox") == 0:
        out["Outbox"] = _comp("UNKNOWN", "outbox has never been used: nothing proves it works", clock=clock, depends=["Database"])
    else:
        out["Outbox"] = _comp("HEALTHY", "no failed or retrying items", clock=clock, depends=["Database"])
    out["Inbox"] = _comp("NOT_CONFIGURED", "no inbox is implemented (bot uses long polling)", clock=clock)
    out["Background jobs"] = _comp("UNKNOWN", "no job runner reports to the dashboard yet; see heartbeats for individual workers", clock=clock)
    return out


def failed_jobs(conn, limit=50):
    return {"publishing": [dict(r) for r in conn.execute("SELECT job_id,publication_id,status,attempts,last_error,updated_at FROM pub_job WHERE status IN ('FAILED','UNCERTAIN') ORDER BY job_id DESC LIMIT ?", (limit,))],
            "outbox": [dict(r) for r in conn.execute("SELECT outbox_id,kind,status,attempts,last_error,updated_at FROM billing_outbox WHERE status='FAILED' ORDER BY outbox_id DESC LIMIT ?", (limit,))]}
