"""Brief 15 editorial suite: draft cannot publish; unverified/disputed/missing evidence blocks; missing human
approval blocks; changed content invalidates approval; approved content enters the queue; invalid transitions rejected."""
import datetime as dt, unittest
from helpers import *
from aihpub import worker
from aihpub.publisher import TelegramPublisher
from aihpub.service import PublishingService
from aihpub.states import PublishingError
from aihbot.timeutil import iso, utcnow


class Editorial(unittest.TestCase):
    def setUp(self):
        self.conn = db()
        self.c = cfg()
        self.svc = PublishingService(self.conn, self.c)

    def test_draft_cannot_be_approved_or_published(self):
        t = make_tool(self.conn)
        pid = self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]), "PUBLIC")
        with self.assertRaises(PublishingError):       # DRAFT_UNPUBLISHED -> APPROVED is not a legal transition
            self.svc.approve(ADMIN, pid)
        with self.assertRaises(PublishingError):
            self.svc.enqueue_now(ADMIN, pid)
        stats = worker.process_due(self.conn, TelegramPublisher(FakeClient()), self.c)
        self.assertEqual(stats["claimed"], 0)
        self.assertEqual(self.svc.get(pid)["status"], "DRAFT_UNPUBLISHED")

    def test_unverified_claim_blocks_approval(self):
        t = make_tool(self.conn, eligible=False)
        pid = self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]), "PUBLIC")
        self.svc.submit_for_review(ADMIN, pid)
        with self.assertRaisesRegex(PublishingError, "eligibility failed"):
            self.svc.approve(ADMIN, pid)

    def test_disputed_critical_claim_blocks(self):
        t = make_tool(self.conn, disputed_critical=True)
        pid = self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]), "PUBLIC")
        self.svc.submit_for_review(ADMIN, pid)
        with self.assertRaisesRegex(PublishingError, "DISPUTED"):
            self.svc.approve(ADMIN, pid)

    def test_missing_evidence_blocks(self):
        for kw in ({"missing_desc": True}, {"missing_pricing": True}, {"expired_pricing": True}):
            t = make_tool(self.conn, **kw)
            pid = self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]), "PUBLIC")
            self.svc.submit_for_review(ADMIN, pid)
            with self.assertRaises(PublishingError, msg=str(kw)):
                self.svc.approve(ADMIN, pid)

    def test_nonexistent_and_duplicate_subjects_block(self):
        t = make_tool(self.conn)
        for subj in (subjects(["TL-0000"]), subjects([t, t])):
            pid = self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subj, "PUBLIC")
            self.svc.submit_for_review(ADMIN, pid)
            with self.assertRaises(PublishingError):
                self.svc.approve(ADMIN, pid)

    def test_comparison_requires_two_tools(self):
        t = make_tool(self.conn)
        pid = self.svc.create_draft(ADMIN, "TOOL_COMPARISON", "Test post", body_for("TOOL_COMPARISON"), subjects([t]), "PUBLIC")
        self.svc.submit_for_review(ADMIN, pid)
        with self.assertRaisesRegex(PublishingError, "needs 2-6 tools"):
            self.svc.approve(ADMIN, pid)

    def test_missing_human_approval_blocks_queue_and_publish(self):
        t = make_tool(self.conn)
        pid = self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]), "PUBLIC")
        self.svc.submit_for_review(ADMIN, pid)
        with self.assertRaises(PermissionError):
            self.svc.approve(999999, pid)              # not on the admin allowlist
        with self.assertRaises(PermissionError):
            self.svc.approve("ai_assistant", pid)      # AI must not approve its own work
        self.assertEqual(self.svc.get(pid)["status"], "EDITORIAL_REVIEW")

    def test_ai_can_draft_but_nothing_more(self):
        t = make_tool(self.conn)
        pid = self.svc.create_draft("ai_assistant", "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]), "PUBLIC")
        self.svc.submit_for_review("ai_assistant", pid)     # submitting for review is drafting work
        with self.assertRaises(PermissionError):
            self.svc.schedule("ai_assistant", pid, iso(utcnow() + dt.timedelta(hours=1)))

    def test_changed_content_invalidates_approval(self):
        pid, _ = approved_publication(self.conn, self.c)
        ap = self.conn.execute("SELECT * FROM pub_approval WHERE publication_id=?", (pid,)).fetchone()
        self.assertEqual(ap["status"], "ACTIVE")
        p = self.svc.edit(ADMIN, pid, body=body_for("TOOL_DISCOVERY", extra="\nMore text."))
        self.assertEqual(p["content_version"], 2)
        self.assertEqual(p["approval_status"], "INVALIDATED")
        self.assertEqual(p["status"], "DRAFT_UNPUBLISHED")
        self.assertEqual(self.conn.execute("SELECT status FROM pub_approval WHERE publication_id=?", (pid,)).fetchone()[0], "INVALIDATED")
        with self.assertRaises(PublishingError):       # no longer approved, cannot schedule
            self.svc.enqueue_now(ADMIN, pid)
        events = [r[0] for r in self.conn.execute("SELECT event_type FROM pub_history WHERE publication_id=?", (pid,))]
        self.assertIn("CONTENT_EDITED", events)

    def test_approved_content_enters_queue(self):
        pid, _ = approved_publication(self.conn, self.c)
        p = self.svc.enqueue_now(ADMIN, pid)
        self.assertEqual(p["status"], "QUEUED")
        job = self.conn.execute("SELECT * FROM pub_job WHERE publication_id=?", (pid,)).fetchone()
        self.assertEqual(job["status"], "QUEUED")
        tg = self.conn.execute("SELECT * FROM pub_target WHERE publication_id=?", (pid,)).fetchone()
        self.assertEqual((tg["target_type"], tg["channel_id"], tg["status"]), ("PUBLIC", PUBLIC_CID, "PENDING"))

    def test_invalid_transitions_rejected(self):
        pid, _ = approved_publication(self.conn, self.c)
        with self.assertRaises(PublishingError):       # APPROVED -> APPROVED
            self.svc.approve(ADMIN, pid)
        with self.assertRaises(PublishingError):       # APPROVED -> EDITORIAL_REVIEW not via revoke/edit
            self.svc.submit_for_review(ADMIN, pid)
        self.svc.cancel(ADMIN, pid)
        with self.assertRaises(PublishingError):       # CANCELLED -> QUEUED
            self.svc.enqueue_now(ADMIN, pid)
        self.svc.archive(ADMIN, pid)
        with self.assertRaises(PublishingError):       # ARCHIVED is terminal
            self.svc.cancel(ADMIN, pid)

    def test_revoked_approval_blocks_scheduling(self):
        pid, _ = approved_publication(self.conn, self.c)
        self.svc.revoke_approval(ADMIN, pid, "needs a second look")
        p = self.svc.get(pid)
        self.assertEqual((p["status"], p["approval_status"]), ("EDITORIAL_REVIEW", "REVOKED"))
        with self.assertRaises(PublishingError):
            self.svc.enqueue_now(ADMIN, pid)


if __name__ == "__main__":
    unittest.main()
