"""Content maintenance and corrections (brief section 10). Corrections never overwrite the original publication:
the correction record keeps the previous and corrected versions, reason, reviewer and Telegram message reference.
A critical wrong claim pauses related scheduled content: every other SCHEDULED/QUEUED publication sharing a subject
is cancelled pending review."""
import json
from . import history
from .publisher import SENT
from .states import PublishingError
from .store import write
from ._deps import BOT_DIR  # noqa: F401
from aihbot.dbtx import tx
from aihbot.timeutil import iso, utcnow


class CorrectionService:
    def __init__(self, conn, service, clock=utcnow):
        self.c, self.svc, self.clock = conn, service, clock

    def flag_and_pause(self, reviewer_id, publication_id, reason):
        """Step 1-3 of the critical-claim workflow: flag the publication, pause related scheduled content."""
        self.svc._admin(reviewer_id)
        p = self.svc.get(publication_id)
        if p is None:
            raise PublishingError("no such publication")
        subjects = json.loads(p["subject_json"])
        related = 0
        for other in self.c.execute(
                "SELECT publication_id, subject_json, status FROM pub_publication WHERE publication_id<>? AND status IN ('SCHEDULED','QUEUED')",
                (publication_id,)).fetchall():
            os_ = json.loads(other["subject_json"])
            if set(os_.get("tool_ids", [])) & set(subjects.get("tool_ids", [])) or \
               set(os_.get("workflow_ids", [])) & set(subjects.get("workflow_ids", [])):
                self.svc.cancel(reviewer_id, other["publication_id"], f"paused: related to flagged publication {publication_id}")
                related += 1
        with tx(self.c):
            history.record(self.c, publication_id, "PUBLICATION_FLAGGED", "HUMAN", reviewer_id, self.clock,
                           reason=str(reason)[:300], related_paused=related)
        return related

    def correct(self, reviewer_id, publication_id, reason, new_body=None, action="EDIT_TELEGRAM"):
        """Record a correction. With new_body the publication gets a new content version (approvals invalidated);
        the original record and history are preserved."""
        self.svc._admin(reviewer_id)
        if action not in ("EDIT_TELEGRAM", "NEW_POST", "RETRACT", "NONE"):
            raise PublishingError("bad correction action")
        with tx(self.c):
            p = self.svc.get(publication_id)
            if p is None:
                raise PublishingError("no such publication")
            now = iso(self.clock())
            cur = write(self.c, "INSERT INTO pub_correction(publication_id,previous_version,reason,action,reviewer_id,status,created_at) VALUES(?,?,?,?,?,'OPEN',?)",
                        (publication_id, p["content_version"], str(reason)[:500], action, reviewer_id, now))
            cid = cur.lastrowid
            history.record(self.c, publication_id, "CORRECTION_OPENED", "HUMAN", reviewer_id, self.clock, correction_id=cid, action=action)
        if new_body is not None:
            self.svc.edit(reviewer_id, publication_id, body=new_body, allow_published=True)
            write(self.c, "UPDATE pub_correction SET corrected_version=? WHERE correction_id=?", (self.svc.get(publication_id)["content_version"], cid))
            self.c.commit()
        return cid

    def apply_edit(self, reviewer_id, publication_id, publisher):
        """Push an open EDIT_TELEGRAM correction to the channel messages that carry the old version."""
        self.svc._admin(reviewer_id)
        p = self.svc.get(publication_id)
        if p is None:
            raise PublishingError("no such publication")
        corr = self.c.execute("SELECT * FROM pub_correction WHERE publication_id=? AND status='OPEN' AND action='EDIT_TELEGRAM' ORDER BY correction_id DESC",
                              (publication_id,)).fetchone()
        if corr is None:
            raise PublishingError("no open edit correction")
        outcomes = []
        for t in self.c.execute("SELECT * FROM pub_target WHERE publication_id=? AND status='SENT' AND telegram_message_id IS NOT NULL",
                                (publication_id,)).fetchall():
            outcome, err = publisher.edit(t["channel_id"], t["telegram_message_id"], p["content_type"], p["body"])
            outcomes.append({"target_type": t["target_type"], "outcome": outcome, "error": err})
            history.record(self.c, publication_id, "CORRECTION_EDIT_" + outcome, "HUMAN", reviewer_id, self.clock,
                           correction_id=corr["correction_id"], target_type=t["target_type"])
        with tx(self.c):
            if all(o["outcome"] == SENT for o in outcomes) and outcomes:
                write(self.c, "UPDATE pub_correction SET status='DONE', corrected_at=? WHERE correction_id=?", (iso(self.clock()), corr["correction_id"]))
        self.c.commit()
        return outcomes

    def retract(self, reviewer_id, publication_id, reason):
        """Retract: archive the publication and record why. History is preserved, nothing is deleted."""
        self.svc._admin(reviewer_id)
        with tx(self.c):
            p = self.svc.get(publication_id)
            if p is None:
                raise PublishingError("no such publication")
            now = iso(self.clock())
            write(self.c, "INSERT INTO pub_correction(publication_id,previous_version,reason,action,reviewer_id,status,created_at,corrected_at) "
                          "VALUES(?,?,?,'RETRACT',?,'DONE',?,?)", (publication_id, p["content_version"], str(reason)[:500], reviewer_id, now, now))
            if p["status"] != "ARCHIVED":
                write(self.c, "UPDATE pub_publication SET status='ARCHIVED', updated_at=? WHERE publication_id=?", (now, publication_id))
            history.record(self.c, publication_id, "RETRACTED", "HUMAN", reviewer_id, self.clock, reason=str(reason)[:300])
        return self.svc.get(publication_id)
