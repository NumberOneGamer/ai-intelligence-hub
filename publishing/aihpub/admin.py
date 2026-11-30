"""Service-level admin foundations (brief section 14). No dashboard exists (Phase 7). Every method checks the actor
against the admin allowlist (the existing trusted Telegram identity mechanism), every refusal and mutation is
audited in pub_history, and no method ever returns the Premium channel id, invite links or tokens."""
from . import history
from .states import PublishingError
from .store import write
from ._deps import BOT_DIR  # noqa: F401
from aihbot.dbtx import tx
from aihbot.timeutil import iso, utcnow


class AdminPublishingService:
    def __init__(self, conn, admin_ids, clock=utcnow):
        self.c, self.admins, self.clock = conn, frozenset(admin_ids), clock

    def _auth(self, actor_id, action, publication_id=None):
        if isinstance(actor_id, bool) or not isinstance(actor_id, int) or actor_id not in self.admins:
            try:
                with tx(self.c):
                    history.record(self.c, publication_id, "UNAUTHORIZED_ADMIN_ACTION", "HUMAN",
                                   actor_id if isinstance(actor_id, int) and not isinstance(actor_id, bool) else None,
                                   self.clock, action=action)
            except Exception:
                pass
            raise PermissionError("not authorised")

    # ---- inspect ----
    def pending_approvals(self, actor_id, limit=50):
        self._auth(actor_id, "pending_approvals")
        return [dict(r) for r in self.c.execute(
            "SELECT publication_id,content_type,title,audience,content_version,status,created_at FROM pub_publication "
            "WHERE status='EDITORIAL_REVIEW' ORDER BY publication_id LIMIT ?", (min(limit, 200),))]

    def scheduled(self, actor_id, limit=100):
        self._auth(actor_id, "scheduled")
        return [dict(r) for r in self.c.execute(
            "SELECT j.job_id,j.publication_id,j.scheduled_at,j.next_attempt_at,j.status,j.attempts,p.content_type,p.title,p.audience "
            "FROM pub_job j JOIN pub_publication p USING(publication_id) WHERE j.status='QUEUED' ORDER BY j.next_attempt_at LIMIT ?",
            (min(limit, 500),))]

    def failures(self, actor_id, limit=100):
        self._auth(actor_id, "failures")
        return {"jobs": [dict(r) for r in self.c.execute(
                    "SELECT job_id,publication_id,status,attempts,last_error,updated_at FROM pub_job WHERE status IN ('FAILED','UNCERTAIN') ORDER BY job_id LIMIT ?",
                    (min(limit, 500),))],
                "targets": [dict(r) for r in self.c.execute(
                    "SELECT target_id,publication_id,target_type,status,attempts,last_error FROM pub_target WHERE status IN ('FAILED','UNCERTAIN') ORDER BY target_id LIMIT ?",
                    (min(limit, 500),))]}

    def channel_config(self, actor_id, cfg):
        self._auth(actor_id, "channel_config")
        return cfg.describe()

    def publication_view(self, actor_id, publication_id):
        self._auth(actor_id, "publication_view", publication_id)
        p = self.c.execute("SELECT * FROM pub_publication WHERE publication_id=?", (publication_id,)).fetchone()
        if p is None:
            raise PublishingError("no such publication")
        d = dict(p)
        d["approvals"] = [dict(r) for r in self.c.execute(
            "SELECT approval_id,reviewer_id,approved_version,audience,status,approved_at,notes FROM pub_approval WHERE publication_id=? ORDER BY approval_id",
            (publication_id,))]
        d["targets"] = [dict(r) for r in self.c.execute(
            "SELECT target_id,target_type,status,telegram_message_id,attempts,attempted_at,published_at,last_error FROM pub_target WHERE publication_id=?",
            (publication_id,))]        # channel_id deliberately omitted: the Premium channel id never leaves the backend
        return d

    def publication_history(self, actor_id, publication_id, limit=200):
        self._auth(actor_id, "publication_history", publication_id)
        return [dict(r) for r in self.c.execute(
            "SELECT * FROM pub_history WHERE publication_id=? ORDER BY history_id LIMIT ?", (publication_id, min(limit, 1000)))]

    def corrections(self, actor_id, status="OPEN", limit=100):
        self._auth(actor_id, "corrections")
        return [dict(r) for r in self.c.execute(
            "SELECT * FROM pub_correction WHERE status=? ORDER BY correction_id LIMIT ?", (status, min(limit, 500)))]

    def calendar(self, actor_id, limit=200):
        """Publication calendar rows: date, time (UTC), content type, target, approval status, scheduling status, result."""
        self._auth(actor_id, "calendar")
        return [dict(r) for r in self.c.execute(
            "SELECT p.publication_id, p.scheduled_at, p.content_type, p.audience, p.approval_status, p.status, "
            "(SELECT group_concat(target_type || '=' || status) FROM pub_target t WHERE t.publication_id=p.publication_id) AS targets "
            "FROM pub_publication p WHERE p.status IN ('APPROVED','SCHEDULED','QUEUED','PUBLISHING','PUBLISH_FAILED','PUBLISHED') "
            "ORDER BY COALESCE(p.scheduled_at, p.created_at) LIMIT ?", (min(limit, 500),))]

    # ---- change ----
    def cancel_job(self, actor_id, job_id, reason=""):
        self._auth(actor_id, "cancel_job")
        with tx(self.c):
            j = self.c.execute("SELECT * FROM pub_job WHERE job_id=?", (job_id,)).fetchone()
            if j is None or j["status"] not in ("QUEUED",):
                raise PublishingError("job is not queued")
            now = iso(self.clock())
            write(self.c, "UPDATE pub_job SET status='CANCELLED', updated_at=? WHERE job_id=?", (now, job_id))
            write(self.c, "UPDATE pub_publication SET status='APPROVED', scheduled_at=NULL, updated_at=? WHERE publication_id=? AND status IN ('SCHEDULED','QUEUED')",
                  (now, j["publication_id"]))
            history.record(self.c, j["publication_id"], "JOB_CANCELLED", "HUMAN", actor_id, self.clock, job_id=job_id, reason=str(reason)[:200])
        return True

    def retry_job(self, actor_id, job_id):
        """Requeue an eligible failed job; failed targets go back to PENDING. UNCERTAIN stays untouched."""
        self._auth(actor_id, "retry_job")
        with tx(self.c):
            j = self.c.execute("SELECT * FROM pub_job WHERE job_id=?", (job_id,)).fetchone()
            if j is None or j["status"] != "FAILED":
                raise PublishingError("only FAILED jobs can be retried; UNCERTAIN needs resolve_uncertain")
            p = self.c.execute("SELECT * FROM pub_publication WHERE publication_id=?", (j["publication_id"],)).fetchone()
            ap = self.c.execute("SELECT * FROM pub_approval WHERE publication_id=? AND status='ACTIVE'", (j["publication_id"],)).fetchone()
            if p is None or ap is None or ap["approved_version"] != p["content_version"]:
                raise PublishingError("approval no longer valid; content needs a fresh review")
            now = iso(self.clock())
            write(self.c, "UPDATE pub_target SET status='PENDING', last_error=NULL WHERE publication_id=? AND status='FAILED'", (j["publication_id"],))
            write(self.c, "UPDATE pub_job SET status='QUEUED', attempts=0, next_attempt_at=?, updated_at=?, last_error=NULL WHERE job_id=?", (now, now, job_id))
            write(self.c, "UPDATE pub_publication SET status='QUEUED', updated_at=? WHERE publication_id=?", (now, j["publication_id"]))
            history.record(self.c, j["publication_id"], "JOB_RETRY_REQUESTED", "HUMAN", actor_id, self.clock, job_id=job_id)
        return True

    def resolve_uncertain(self, actor_id, target_id, resolution, message_id=None):
        """Reconcile an ambiguous Telegram outcome after operator investigation in the channel itself:
        resolution='sent' records the real message id (no resend); 'unsent' returns the target to PENDING for retry."""
        self._auth(actor_id, "resolve_uncertain")
        if resolution not in ("sent", "unsent"):
            raise PublishingError("resolution must be 'sent' or 'unsent'")
        with tx(self.c):
            t = self.c.execute("SELECT * FROM pub_target WHERE target_id=?", (target_id,)).fetchone()
            if t is None or t["status"] != "UNCERTAIN":
                raise PublishingError("target is not UNCERTAIN")
            now = iso(self.clock())
            if resolution == "sent":
                if not isinstance(message_id, int) or isinstance(message_id, bool) or message_id <= 0:
                    raise PublishingError("a positive Telegram message id is required to confirm a send")
                write(self.c, "UPDATE pub_target SET status='SENT', telegram_message_id=?, published_at=?, last_error=NULL WHERE target_id=?",
                      (message_id, now, target_id))
            else:
                write(self.c, "UPDATE pub_target SET status='PENDING', last_error=NULL WHERE target_id=?", (target_id,))
            history.record(self.c, t["publication_id"], "UNCERTAIN_RESOLVED_" + resolution.upper(), "HUMAN", actor_id,
                           self.clock, target_id=target_id)
            left = self.c.execute("SELECT count(*) FROM pub_target WHERE publication_id=? AND status IN ('PENDING','FAILED','UNCERTAIN')",
                                  (t["publication_id"],)).fetchone()[0]
            if resolution == "sent" and left == 0:
                write(self.c, "UPDATE pub_publication SET status='PUBLISHED', published_at=?, updated_at=? WHERE publication_id=? AND status='PUBLISH_FAILED'",
                      (now, now, t["publication_id"]))
                history.record(self.c, t["publication_id"], "PUBLISHED", "SYSTEM", None, self.clock, via="operator_reconciliation")
        return True
