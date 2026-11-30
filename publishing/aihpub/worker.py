"""Queue processing, retries, failure reporting and idempotency (brief sections 7, 8, 13.1).
One approved version is published at most once per target channel: the job's dedupe key blocks duplicate jobs, the
target row blocks duplicate sends, and the job claim is an atomic UPDATE so two workers cannot take the same job.
Each target is processed independently; partial success is recorded per target and a publication is PUBLISHED only
when every target is SENT."""
import datetime as dt, hashlib
from . import history
from .publisher import SENT, RETRYABLE, UNCERTAIN, PERMANENT
from .store import write
from ._deps import BOT_DIR  # noqa: F401
from aihbot.timeutil import iso, parse, utcnow


def _backoff(cfg, attempts):
    return min(cfg.retry_backoff_seconds * (2 ** max(0, attempts - 1)), cfg.max_backoff_seconds)


def recover_interrupted(conn, clock=utcnow, stale_seconds=600):
    """A worker that died mid-job leaves RUNNING jobs and SENDING targets. Requeue them; a SENDING target without a
    message id goes back to PENDING (the send may not have happened; Telegram dedupe is covered by the target guard),
    one with a message id is already SENT."""
    now = clock()
    cut = iso(now - dt.timedelta(seconds=stale_seconds))
    n = 0
    for j in conn.execute("SELECT * FROM pub_job WHERE status='RUNNING' AND last_attempt_at < ?", (cut,)).fetchall():
        ambiguous = 0
        for t in conn.execute("SELECT * FROM pub_target WHERE publication_id=? AND status='SENDING'", (j["publication_id"],)).fetchall():
            if t["telegram_message_id"] is not None:
                write(conn, "UPDATE pub_target SET status='SENT', published_at=COALESCE(published_at, ?) WHERE target_id=?", (iso(now), t["target_id"]))
            else:
                # The process died while this send was in flight: Telegram may or may not have delivered it. A blind resend can post
                # twice, so the target is held for operator reconciliation (Phase 8 finding P8-F03, brief rule: no blind retry).
                write(conn, "UPDATE pub_target SET status='UNCERTAIN', last_error='process interrupted during send; delivery unknown' WHERE target_id=?", (t["target_id"],))
                ambiguous += 1
        if ambiguous:
            write(conn, "UPDATE pub_job SET status='UNCERTAIN', updated_at=?, last_error='interrupted during send; operator reconciliation required' WHERE job_id=? AND status='RUNNING'",
                  (iso(now), j["job_id"]))
            write(conn, "UPDATE pub_publication SET status='PUBLISH_FAILED', updated_at=? WHERE publication_id=?", (iso(now), j["publication_id"]))
            history.record(conn, j["publication_id"], "JOB_RECOVERED_UNCERTAIN", "SYSTEM", None, clock, job_id=j["job_id"])
        else:
            write(conn, "UPDATE pub_job SET status='QUEUED', next_attempt_at=?, updated_at=? WHERE job_id=? AND status='RUNNING'",
                  (iso(now), iso(now), j["job_id"]))
            history.record(conn, j["publication_id"], "JOB_RECOVERED", "SYSTEM", None, clock, job_id=j["job_id"])
        n += 1
    return n


def process_due(conn, publisher, cfg, clock=utcnow, limit=20):
    """Process due QUEUED jobs. Returns a stats dict. Missed jobs (next_attempt_at in the past) are picked up by the
    same query, so a stopped worker never loses a scheduled publication."""
    now = clock()
    stats = {"published": 0, "retried": 0, "failed": 0, "uncertain": 0, "skipped": 0, "claimed": 0}
    due = conn.execute("SELECT * FROM pub_job WHERE status='QUEUED' AND next_attempt_at <= ? ORDER BY next_attempt_at LIMIT ?",
                       (iso(now), limit)).fetchall()
    for job in due:
        claimed = write(conn, "UPDATE pub_job SET status='RUNNING', attempts=attempts+1, last_attempt_at=?, updated_at=? "
                              "WHERE job_id=? AND status='QUEUED'", (iso(now), iso(now), job["job_id"])).rowcount
        if not claimed:
            stats["skipped"] += 1          # another worker took it first
            continue
        stats["claimed"] += 1
        p = conn.execute("SELECT * FROM pub_publication WHERE publication_id=?", (job["publication_id"],)).fetchone()
        outcome = _run_job(conn, publisher, cfg, job, p, now, clock)
        stats[outcome] = stats.get(outcome, 0) + 1
    return stats


def _run_job(conn, publisher, cfg, job, p, now, clock):
    t = iso(now)
    approval = conn.execute("SELECT * FROM pub_approval WHERE publication_id=? AND status='ACTIVE'", (job["publication_id"],)).fetchone()
    if (p is None or p["status"] not in ("QUEUED", "SCHEDULED", "PUBLISHING", "PUBLISH_FAILED")
            or approval is None or approval["approved_version"] != p["content_version"]
            or approval["body_sha256"] != p["body_sha256"]
            or approval["body_sha256"] != hashlib.sha256(p["body"].encode("utf-8")).hexdigest()
            or approval["audience"] != p["audience"]):
        # approval revoked, content changed after scheduling, or publication cancelled: never publish (13.1)
        write(conn, "UPDATE pub_job SET status='CANCELLED', completed_at=?, updated_at=?, last_error='approval no longer valid' WHERE job_id=?",
              (t, t, job["job_id"]))
        if p is not None and p["status"] in ("QUEUED", "SCHEDULED", "PUBLISHING", "PUBLISH_FAILED"):
            write(conn, "UPDATE pub_publication SET status='EDITORIAL_REVIEW', updated_at=? WHERE publication_id=?", (t, p["publication_id"]))
            history.record(conn, p["publication_id"], "JOB_CANCELLED_STALE_APPROVAL", "SYSTEM", None, clock, job_id=job["job_id"])
        return "skipped"
    write(conn, "UPDATE pub_publication SET status='PUBLISHING', updated_at=? WHERE publication_id=?", (t, p["publication_id"]))
    targets = conn.execute("SELECT * FROM pub_target WHERE publication_id=? AND status IN ('PENDING','FAILED') ORDER BY target_type DESC", (p["publication_id"],)).fetchall()
    uncertain = retryable = permanent = 0
    for tg in targets:
        write(conn, "UPDATE pub_target SET status='SENDING', attempts=attempts+1, attempted_at=? WHERE target_id=? AND status IN ('PENDING','FAILED')",
              (t, tg["target_id"]))
        outcome, mid, err = publisher.send(tg["channel_id"], p["content_type"], p["body"])
        if outcome == SENT:
            write(conn, "UPDATE pub_target SET status='SENT', telegram_message_id=?, published_at=?, last_error=NULL WHERE target_id=?",
                  (mid, t, tg["target_id"]))
            history.record(conn, p["publication_id"], "TARGET_SENT", "SYSTEM", None, clock, target_type=tg["target_type"], message_id=mid)
        else:
            status = {"RETRYABLE": "FAILED", "UNCERTAIN": "UNCERTAIN", "PERMANENT": "FAILED"}[outcome]
            write(conn, "UPDATE pub_target SET status=?, last_error=? WHERE target_id=?", (status, (err or "")[:300], tg["target_id"]))
            history.record(conn, p["publication_id"], "TARGET_" + outcome, "SYSTEM", None, clock, target_type=tg["target_type"], error=(err or "")[:200])
            uncertain += outcome == UNCERTAIN
            retryable += outcome == RETRYABLE
            permanent += outcome == PERMANENT
    remaining = conn.execute("SELECT count(*) FROM pub_target WHERE publication_id=? AND status IN ('PENDING','FAILED')", (p["publication_id"],)).fetchone()[0]
    if uncertain:
        write(conn, "UPDATE pub_job SET status='UNCERTAIN', updated_at=?, last_error='ambiguous Telegram outcome; operator reconciliation required' WHERE job_id=?", (t, job["job_id"]))
        write(conn, "UPDATE pub_publication SET status='PUBLISH_FAILED', updated_at=? WHERE publication_id=?", (t, p["publication_id"]))
        history.record(conn, p["publication_id"], "OUTCOME_UNCERTAIN", "SYSTEM", None, clock, job_id=job["job_id"])
        return "uncertain"
    if remaining == 0:
        write(conn, "UPDATE pub_job SET status='DONE', completed_at=?, updated_at=? WHERE job_id=?", (t, t, job["job_id"]))
        write(conn, "UPDATE pub_publication SET status='PUBLISHED', published_at=?, updated_at=? WHERE publication_id=?", (t, t, p["publication_id"]))
        history.record(conn, p["publication_id"], "PUBLISHED", "SYSTEM", None, clock, version=p["content_version"])
        return "published"
    if job["attempts"] + 1 < job["max_attempts"] and retryable and not permanent:
        nxt = iso(now + dt.timedelta(seconds=_backoff(cfg, job["attempts"] + 1)))
        write(conn, "UPDATE pub_job SET status='QUEUED', next_attempt_at=?, updated_at=?, last_error='recoverable failure, retry scheduled' WHERE job_id=?",
              (nxt, t, job["job_id"]))
        history.record(conn, p["publication_id"], "JOB_RETRY_SCHEDULED", "SYSTEM", None, clock, job_id=job["job_id"], next_attempt_at=nxt)
        return "retried"
    write(conn, "UPDATE pub_job SET status='FAILED', completed_at=?, updated_at=?, last_error='attempts exhausted or permanent failure' WHERE job_id=?",
          (t, t, job["job_id"]))
    write(conn, "UPDATE pub_publication SET status='PUBLISH_FAILED', updated_at=? WHERE publication_id=?", (t, p["publication_id"]))
    history.record(conn, p["publication_id"], "PUBLISH_FAILED", "SYSTEM", None, clock, job_id=job["job_id"],
                   sent_targets=conn.execute("SELECT count(*) FROM pub_target WHERE publication_id=? AND status='SENT'", (p["publication_id"],)).fetchone()[0])
    return "failed"
