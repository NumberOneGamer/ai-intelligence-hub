"""Operational alerts (brief 15.1). One row per condition (dedupe_key): a repeat updates last_seen and the occurrence count
instead of adding rows. Conditions that stop being true are RESOLVED automatically; an ACKNOWLEDGED alert stays quiet while
the condition persists. No external notification service is used (none approved): alerts are shown in the dashboard and
written to the audit log."""
import datetime as dt, json
from . import _deps  # noqa: F401
from . import auditlog
from aihbot.timeutil import iso, utcnow


def _conditions(c, clock, pub_cfg=None, config_errors=()):
    now = clock()
    since = iso(now - dt.timedelta(hours=24))
    q = lambda sql, a=(): c.execute(sql, a).fetchone()[0]
    out = []
    n = q("SELECT count(*) FROM billing_audit_event WHERE event_type='PAYMENT_PROCESSING_ERROR' AND ts>=?", (since,))
    if n:
        out.append(("payment_processing_failure", "CRITICAL", "billing", None, f"{n} payment processing error(s) in 24h"))
    n = q("SELECT count(*) FROM billing_payment WHERE status='REVIEW'")
    if n:
        out.append(("unresolved_payment_receipt", "CRITICAL", "billing", None, f"{n} payment(s) in REVIEW (money reported, not matched)"))
    n = q("SELECT count(*) FROM billing_audit_event WHERE event_type IN ('PAYMENT_REVIEW','PAYMENT_UNMATCHED') AND ts>=?", (since,))
    if n and not q("SELECT count(*) FROM billing_payment WHERE status='REVIEW'"):
        out.append(("membership_activation_failure", "WARNING", "billing", None, f"{n} unmatched/review payment event(s) in 24h"))
    n = q("SELECT count(*) FROM billing_membership WHERE status IN ('ACTIVE','EXPIRING_SOON','CANCELLED') AND expires_at<?", (iso(now - dt.timedelta(minutes=15)),))
    if n:
        out.append(("expiration_worker_failure", "WARNING", "membership", None, f"{n} membership(s) past expiry still entitled"))
    n = q("SELECT count(*) FROM billing_access_provisioning WHERE status='FAILED'") + q("SELECT count(*) FROM billing_outbox WHERE status='FAILED'")
    if n:
        out.append(("premium_access_provisioning_failure", "WARNING", "provisioning", None, f"{n} failed provisioning/outbox item(s)"))
    n = q("SELECT count(*) FROM pub_job WHERE status IN ('FAILED','UNCERTAIN')")
    if n:
        out.append(("publishing_failure", "WARNING", "publishing", None, f"{n} failed or uncertain publishing job(s)"))
    n = q("SELECT count(*) FROM pub_job WHERE status='QUEUED' AND next_attempt_at<?", (iso(now - dt.timedelta(minutes=15)),))
    if n:
        out.append(("repeated_scheduler_failure", "WARNING", "scheduler", None, f"{n} queued job(s) overdue by more than 15 minutes"))
    n = q("SELECT count(*) FROM admin_audit WHERE result='DENIED' AND ts>=?", (since,)) + q("SELECT count(*) FROM billing_audit_event WHERE event_type='UNAUTHORIZED_ADMIN_ACTION' AND ts>=?", (since,)) \
        + q("SELECT count(*) FROM pub_history WHERE event_type='UNAUTHORIZED_ADMIN_ACTION' AND ts>=?", (since,))
    if n >= 3:
        out.append(("unauthorized_access_attempts", "WARNING", "security", None, f"{n} denied or unauthorized attempt(s) in 24h"))
    for i, e in enumerate(config_errors):
        out.append(("critical_configuration_error", "CRITICAL", "config", f"cfg{i}", str(e)[:200]))
    return out


def refresh(c, clock=utcnow, pub_cfg=None, config_errors=(), db_ok=True):
    """Idempotent: safe to call on every health-page load. Returns the list of currently open alert rows."""
    now = iso(clock())
    conds = _conditions(c, clock, pub_cfg, config_errors) if db_ok else [("database_connectivity_failure", "CRITICAL", "database", None, "database check failed")]
    keys = set()
    for typ, sev, src, ref, detail in conds:
        key = f"{typ}:{ref or ''}"
        keys.add(key)
        r = c.execute("SELECT alert_id,status FROM admin_alert WHERE dedupe_key=?", (key,)).fetchone()
        if r is None:
            c.execute("INSERT INTO admin_alert(dedupe_key,alert_type,severity,status,source,entity_reference,detail,occurrences,first_seen_at,last_seen_at) VALUES(?,?,?,?,?,?,?,1,?,?)", (key, typ, sev, "OPEN", src, ref, detail, now, now))
            auditlog.record(c, None, "ALERT_OPENED", "alert", key, "OK", detail, clock)
        elif r["status"] == "RESOLVED":
            c.execute("UPDATE admin_alert SET status='OPEN', severity=?, detail=?, occurrences=occurrences+1, last_seen_at=?, resolved_at=NULL, acknowledged_by=NULL WHERE alert_id=?", (sev, detail, now, r["alert_id"]))
            auditlog.record(c, None, "ALERT_REOPENED", "alert", key, "OK", detail, clock)
        else:
            c.execute("UPDATE admin_alert SET severity=?, detail=?, occurrences=occurrences+1, last_seen_at=? WHERE alert_id=?", (sev, detail, now, r["alert_id"]))
    for r in c.execute("SELECT alert_id,dedupe_key FROM admin_alert WHERE status IN ('OPEN','ACKNOWLEDGED')").fetchall():
        if r["dedupe_key"] not in keys:
            c.execute("UPDATE admin_alert SET status='RESOLVED', resolved_at=? WHERE alert_id=?", (now, r["alert_id"]))
    return [dict(r) for r in c.execute("SELECT * FROM admin_alert WHERE status IN ('OPEN','ACKNOWLEDGED') ORDER BY CASE severity WHEN 'CRITICAL' THEN 0 WHEN 'WARNING' THEN 1 ELSE 2 END, alert_id")]
