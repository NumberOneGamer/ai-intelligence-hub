"""The editorial publishing pipeline (brief section 6). Backend enforcement of the state machine, eligibility and
human approval. AI actors may create drafts only; approval, scheduling and publishing require a human admin id.
A material change (title, body, audience, subjects) invalidates any existing approval and requires a new review."""
import hashlib, json
from . import eligibility, history, templates
from .states import PublishingError, TRANSITIONS, CONTENT_TYPES, AUDIENCES, check_transition
from .store import write
from ._deps import BOT_DIR  # noqa: F401
from aihbot.dbtx import tx
from aihbot.timeutil import iso, parse, utcnow


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _actor(actor):
    """Returns (actor_type, actor_id). Humans are numeric Telegram ids; the AI actor is the literal 'ai_assistant'."""
    if isinstance(actor, str) and actor == "ai_assistant":
        return "AI_ASSISTANT", "ai_assistant"
    if isinstance(actor, bool) or not isinstance(actor, int) or actor <= 0:
        raise PublishingError("actor must be a positive Telegram user id or 'ai_assistant'")
    return "HUMAN", str(actor)


class PublishingService:
    def __init__(self, conn, config=None, clock=utcnow):
        self.c, self.cfg, self.clock = conn, config, clock
        self.admins = frozenset(config.admin_user_ids) if config else frozenset()

    def _admin(self, actor):
        """Human-approval identity: the existing trusted Telegram identity mechanism (AIH_ADMIN_USER_IDS)."""
        atype, _ = _actor(actor)
        if atype != "HUMAN":
            raise PermissionError("AI cannot approve, schedule or publish")
        # Fail closed (Phase 8 finding P8-F01): an empty or missing allowlist authorises nobody. It used to authorise every id.
        if not self.admins or actor not in self.admins:
            raise PermissionError("not an authorised editor/admin")

    def get(self, publication_id):
        return self.c.execute("SELECT * FROM pub_publication WHERE publication_id=?", (publication_id,)).fetchone()

    # ---- drafting (AI may assist; nothing here approves or publishes) ----
    def create_draft(self, actor, content_type, title, body, subjects=None, audience=None):
        atype, aid = _actor(actor)
        if content_type not in CONTENT_TYPES:
            raise PublishingError(f"unknown content type {content_type!r}")
        if audience is not None and audience not in AUDIENCES:
            raise PublishingError("audience must be PUBLIC or PREMIUM")
        premium_cid = self.cfg.premium_channel_id if self.cfg else ""
        issues = templates.body_issues(content_type, body, premium_cid)
        if issues:
            raise PublishingError("body fails quality checks: " + "; ".join(issues))
        now = iso(self.clock())
        with tx(self.c):
            cur = write(self.c, "INSERT INTO pub_publication(content_type,subject_json,title,body,audience,body_sha256,approval_status,status,created_by,created_at,updated_at) "
                                "VALUES(?,?,?,?,?,?, 'NONE','DRAFT_UNPUBLISHED',?,?,?)",
                        (content_type, json.dumps(subjects or {"tool_ids": [], "workflow_ids": []}), title.strip(), body,
                         audience, sha256(body), f"{atype.lower()}:{aid}", now, now))
            pid = cur.lastrowid
            history.record(self.c, pid, "DRAFT_CREATED", atype, aid, self.clock, content_type=content_type, title=title.strip()[:80])
        return pid

    def edit(self, actor, publication_id, title=None, body=None, subjects=None, audience=None, also_premium=None, allow_published=False):
        """A material change: bumps content_version, invalidates every ACTIVE approval, cancels pending jobs and
        returns the publication to DRAFT_UNPUBLISHED for a fresh review (brief section 6.1)."""
        atype, aid = _actor(actor)
        with tx(self.c):
            p = self.get(publication_id)
            if p is None:
                raise PublishingError("no such publication")
            if p["status"] in ("PUBLISHING", "CANCELLED", "ARCHIVED") or (p["status"] == "PUBLISHED" and not allow_published):
                raise PublishingError(f"cannot edit a publication in {p['status']} (use the correction workflow)")
            new_title = (title if title is not None else p["title"]).strip()
            new_body = body if body is not None else p["body"]
            new_subjects = json.dumps(subjects) if subjects is not None else p["subject_json"]
            new_audience = audience if audience is not None else p["audience"]
            new_also = int(also_premium) if also_premium is not None else p["also_premium"]
            if new_audience is not None and new_audience not in AUDIENCES:
                raise PublishingError("audience must be PUBLIC or PREMIUM")
            if new_audience == "PREMIUM" and new_also:
                raise PublishingError("PREMIUM content can never target the public channel")
            premium_cid = self.cfg.premium_channel_id if self.cfg else ""
            issues = templates.body_issues(p["content_type"], new_body, premium_cid)
            if issues:
                raise PublishingError("body fails quality checks: " + "; ".join(issues))
            now = iso(self.clock())
            invalidated = write(self.c, "UPDATE pub_approval SET status='INVALIDATED' WHERE publication_id=? AND status='ACTIVE'", (publication_id,)).rowcount
            write(self.c, "UPDATE pub_job SET status='CANCELLED', updated_at=? WHERE publication_id=? AND status IN ('QUEUED','RUNNING')", (now, publication_id))
            write(self.c, "UPDATE pub_publication SET title=?, body=?, subject_json=?, audience=?, also_premium=?, content_version=content_version+1, "
                          "body_sha256=?, approval_status=?, status='DRAFT_UNPUBLISHED', scheduled_at=NULL, updated_at=? WHERE publication_id=?",
                  (new_title, new_body, new_subjects, new_audience, new_also, sha256(new_body),
                   "INVALIDATED" if invalidated else "NONE", now, publication_id))
            history.record(self.c, publication_id, "CONTENT_EDITED", atype, aid, self.clock,
                           version=self.get(publication_id)["content_version"], approvals_invalidated=invalidated)
        return self.get(publication_id)

    # ---- review and approval ----
    def submit_for_review(self, actor, publication_id):
        atype, aid = _actor(actor)
        with tx(self.c):
            p = self.get(publication_id)
            if p is None:
                raise PublishingError("no such publication")
            if p["status"] != "DRAFT_UNPUBLISHED":
                raise PublishingError(f"only a draft can be submitted for review (status is {p['status']})")
            now = iso(self.clock())
            write(self.c, "UPDATE pub_publication SET status='EDITORIAL_REVIEW', approval_status='PENDING', updated_at=? WHERE publication_id=?", (now, publication_id))
            history.record(self.c, publication_id, "SUBMITTED_FOR_REVIEW", atype, aid, self.clock)
        return self.get(publication_id)

    def approve(self, reviewer_id, publication_id, audience=None, evidence=(), quality=None, notes=""):
        """Human approval only. Re-checks eligibility and body quality at approval time, binds the approval to the
        exact content version and body hash, and records reviewer identity, evidence and quality results (6.1)."""
        self._admin(reviewer_id)
        with tx(self.c):
            p = self.get(publication_id)
            if p is None:
                raise PublishingError("no such publication")
            check_transition(p["status"], "APPROVED")
            aud = audience if audience is not None else p["audience"]
            if aud not in AUDIENCES:
                raise PublishingError("audience missing or invalid: approval is BLOCKED, not defaulted to PUBLIC")
            if aud == "PREMIUM" and p["also_premium"]:
                raise PublishingError("PREMIUM content can never target the public channel")
            issues = eligibility.evaluate(self.c, p["content_type"], p["subject_json"], self.clock())
            issues += templates.body_issues(p["content_type"], p["body"], self.cfg.premium_channel_id if self.cfg else "")
            if issues:
                raise PublishingError("eligibility failed: " + "; ".join(issues))
            now = iso(self.clock())
            write(self.c, "INSERT INTO pub_approval(publication_id,reviewer_id,approved_version,body_sha256,audience,evidence_json,quality_json,notes,status,approved_at,created_at) "
                          "VALUES(?,?,?,?,?,?,?,?,'ACTIVE',?,?)",
                  (publication_id, reviewer_id, p["content_version"], p["body_sha256"], aud,
                   json.dumps(list(evidence)), json.dumps(quality or {}), str(notes)[:500], now, now))
            write(self.c, "UPDATE pub_publication SET audience=?, status='APPROVED', approval_status='APPROVED', updated_at=? WHERE publication_id=?",
                  (aud, now, publication_id))
            history.record(self.c, publication_id, "APPROVED", "HUMAN", reviewer_id, self.clock,
                           version=p["content_version"], audience=aud)
        return self.get(publication_id)

    def revoke_approval(self, reviewer_id, publication_id, reason):
        """Approval revoked before publishing: pending jobs are cancelled and the publication returns to review."""
        self._admin(reviewer_id)
        with tx(self.c):
            p = self.get(publication_id)
            if p is None:
                raise PublishingError("no such publication")
            if p["status"] not in ("APPROVED", "SCHEDULED", "QUEUED", "PUBLISH_FAILED"):
                raise PublishingError(f"no approval to revoke in {p['status']}")
            now = iso(self.clock())
            write(self.c, "UPDATE pub_approval SET status='REVOKED' WHERE publication_id=? AND status='ACTIVE'", (publication_id,))
            write(self.c, "UPDATE pub_job SET status='CANCELLED', updated_at=? WHERE publication_id=? AND status IN ('QUEUED','RUNNING')", (now, publication_id))
            write(self.c, "UPDATE pub_publication SET status='EDITORIAL_REVIEW', approval_status='REVOKED', scheduled_at=NULL, updated_at=? WHERE publication_id=?",
                  (now, publication_id))
            history.record(self.c, publication_id, "APPROVAL_REVOKED", "HUMAN", reviewer_id, self.clock, reason=str(reason)[:300])
        return self.get(publication_id)

    # ---- scheduling ----
    def _require_approved(self, p):
        if p is None:
            raise PublishingError("no such publication")
        if p["status"] != "APPROVED" or p["approval_status"] != "APPROVED":
            raise PublishingError(f"publication is {p['status']}/{p['approval_status']}, not approved")

    def schedule(self, actor, publication_id, scheduled_at):
        """Schedule an approved publication. scheduled_at is UTC ISO; the editorial timezone is display-only."""
        self._admin(actor)
        when = iso(parse(scheduled_at)) if isinstance(scheduled_at, str) else iso(scheduled_at)
        if when <= iso(self.clock()):
            raise PublishingError("scheduled time must be in the future (UTC)")
        with tx(self.c):
            p = self.get(publication_id)
            self._require_approved(p)
            check_transition(p["status"], "SCHEDULED")
            self._ensure_targets(p)
            now = iso(self.clock())
            write(self.c, "INSERT INTO pub_job(publication_id,dedupe_key,scheduled_at,status,max_attempts,next_attempt_at,created_at,updated_at) "
                          "VALUES(?,?,?,'QUEUED',?,?,?,?)",
                  (publication_id, f"pub:{publication_id}:v{p['content_version']}", when,
                   self.cfg.max_attempts if self.cfg else 3, when, now, now))
            write(self.c, "UPDATE pub_publication SET status='SCHEDULED', scheduled_at=?, updated_at=? WHERE publication_id=?", (when, now, publication_id))
            history.record(self.c, publication_id, "SCHEDULED", "HUMAN", actor, self.clock, scheduled_at=when, version=p["content_version"])
        return self.get(publication_id)

    def enqueue_now(self, actor, publication_id):
        """Immediate publication after approval (brief section 7)."""
        self._admin(actor)
        now = iso(self.clock())
        with tx(self.c):
            p = self.get(publication_id)
            self._require_approved(p)
            check_transition(p["status"], "QUEUED")
            self._ensure_targets(p)
            write(self.c, "INSERT INTO pub_job(publication_id,dedupe_key,scheduled_at,status,max_attempts,next_attempt_at,created_at,updated_at) "
                          "VALUES(?,?,?,'QUEUED',?,?,?,?)",
                  (publication_id, f"pub:{publication_id}:v{p['content_version']}", now,
                   self.cfg.max_attempts if self.cfg else 3, now, now, now))
            write(self.c, "UPDATE pub_publication SET status='QUEUED', scheduled_at=?, updated_at=? WHERE publication_id=?", (now, now, publication_id))
            history.record(self.c, publication_id, "QUEUED", "HUMAN", actor, self.clock, version=p["content_version"])
        return self.get(publication_id)

    def _ensure_targets(self, p):
        """Target channels derive from audience only, at the backend. PUBLIC -> public channel (and optionally the
        Premium channel when also_premium is set, since free content is safe for members). PREMIUM -> Premium channel
        only. A missing channel for a required audience raises here; it never silently reroutes."""
        types = []
        if p["audience"] == "PUBLIC":
            types.append("PUBLIC")
            if p["also_premium"]:
                types.append("PREMIUM")
        elif p["audience"] == "PREMIUM":
            types.append("PREMIUM")
        else:
            raise PublishingError("audience missing or invalid: publishing is BLOCKED, not defaulted to PUBLIC")
        for t in types:
            cid = self.cfg.channel_for(t) if self.cfg else ""
            if not cid:
                raise PublishingError(f"{t} channel is not configured; {t} publishing is blocked")
            write(self.c, "INSERT OR IGNORE INTO pub_target(publication_id,target_type,channel_id,status) VALUES(?,?,?,'PENDING')",
                  (p["publication_id"], t, cid))

    def reschedule(self, actor, publication_id, scheduled_at):
        self._admin(actor)
        when = iso(parse(scheduled_at)) if isinstance(scheduled_at, str) else iso(scheduled_at)
        if when <= iso(self.clock()):
            raise PublishingError("scheduled time must be in the future (UTC)")
        with tx(self.c):
            p = self.get(publication_id)
            if p is None or p["status"] not in ("SCHEDULED", "QUEUED", "PUBLISH_FAILED"):
                raise PublishingError(f"cannot reschedule from {p['status'] if p else 'missing'}")
            now = iso(self.clock())
            write(self.c, "UPDATE pub_job SET status='QUEUED', scheduled_at=?, next_attempt_at=?, attempts=0, last_error=NULL, updated_at=? "
                          "WHERE publication_id=? AND status IN ('QUEUED','FAILED')", (when, when, now, publication_id))
            write(self.c, "UPDATE pub_publication SET status='SCHEDULED', scheduled_at=?, updated_at=? WHERE publication_id=?", (when, now, publication_id))
            history.record(self.c, publication_id, "RESCHEDULED", "HUMAN", actor, self.clock, scheduled_at=when)
        return self.get(publication_id)

    def cancel(self, actor, publication_id, reason=""):
        atype, aid = _actor(actor)
        with tx(self.c):
            p = self.get(publication_id)
            if p is None:
                raise PublishingError("no such publication")
            check_transition(p["status"], "CANCELLED")
            now = iso(self.clock())
            write(self.c, "UPDATE pub_job SET status='CANCELLED', updated_at=? WHERE publication_id=? AND status IN ('QUEUED','RUNNING')", (now, publication_id))
            write(self.c, "UPDATE pub_target SET status='SKIPPED' WHERE publication_id=? AND status IN ('PENDING','FAILED')", (publication_id,))
            write(self.c, "UPDATE pub_publication SET status='CANCELLED', updated_at=? WHERE publication_id=?", (now, publication_id))
            history.record(self.c, publication_id, "CANCELLED", atype, aid, self.clock, reason=str(reason)[:300])
        return self.get(publication_id)

    def archive(self, actor, publication_id):
        atype, aid = _actor(actor)
        with tx(self.c):
            p = self.get(publication_id)
            if p is None:
                raise PublishingError("no such publication")
            check_transition(p["status"], "ARCHIVED")
            now = iso(self.clock())
            write(self.c, "UPDATE pub_publication SET status='ARCHIVED', updated_at=? WHERE publication_id=?", (now, publication_id))
            history.record(self.c, publication_id, "ARCHIVED", atype, aid, self.clock)
        return self.get(publication_id)
