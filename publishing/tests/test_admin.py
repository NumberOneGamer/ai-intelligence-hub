"""Brief 14/15: admin foundations are authorized, audited and complete enough to run the pipeline without a dashboard."""
import unittest
from helpers import *
from aihpub import worker
from aihpub.admin import AdminPublishingService
from aihpub.publisher import TelegramPublisher
from aihpub.service import PublishingService
from aihpub.states import PublishingError


class Admin(unittest.TestCase):
    def setUp(self):
        self.conn = db()
        self.c = cfg()
        self.svc = PublishingService(self.conn, self.c)
        self.adm = AdminPublishingService(self.conn, self.c.admin_user_ids)

    def test_pending_approvals_and_calendar(self):
        t = make_tool(self.conn)
        pid = self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]), "PUBLIC")
        self.svc.submit_for_review(ADMIN, pid)
        self.assertEqual([r["publication_id"] for r in self.adm.pending_approvals(ADMIN)], [pid])
        self.svc.approve(ADMIN, pid)
        self.svc.schedule(ADMIN, pid, "2030-01-01T09:00:00Z")
        sched = self.adm.scheduled(ADMIN)
        self.assertEqual(len(sched), 1)
        cal = self.adm.calendar(ADMIN)
        self.assertEqual(cal[0]["scheduled_at"], "2030-01-01T09:00:00Z")
        self.assertIn("PUBLIC=PENDING", cal[0]["targets"])

    def test_publication_view_hides_channel_id(self):
        pid, _ = approved_publication(self.conn, self.c, audience="PREMIUM", content_type="PREMIUM_RESEARCH_BRIEF")
        self.svc.enqueue_now(ADMIN, pid)
        v = self.adm.publication_view(ADMIN, pid)
        self.assertNotIn("channel_id", v["targets"][0])
        self.assertEqual(v["targets"][0]["target_type"], "PREMIUM")

    def test_failures_and_retry(self):
        pid, _ = approved_publication(self.conn, self.c)
        self.svc.enqueue_now(ADMIN, pid)
        worker.process_due(self.conn, TelegramPublisher(FakeClient([403]), PREMIUM_CID), self.c)
        f = self.adm.failures(ADMIN)
        self.assertEqual(len(f["jobs"]), 1)
        self.assertTrue(self.adm.retry_job(ADMIN, f["jobs"][0]["job_id"]))
        self.assertEqual(self.conn.execute("SELECT status FROM pub_target WHERE publication_id=?", (pid,)).fetchone()[0], "PENDING")
        worker.process_due(self.conn, TelegramPublisher(FakeClient(), PREMIUM_CID), self.c)
        self.assertEqual(self.svc.get(pid)["status"], "PUBLISHED")

    def test_cancel_job_returns_publication_to_approved(self):
        pid, _ = approved_publication(self.conn, self.c)
        self.svc.schedule(ADMIN, pid, "2030-01-01T09:00:00Z")
        jid = self.conn.execute("SELECT job_id FROM pub_job WHERE publication_id=?", (pid,)).fetchone()[0]
        self.assertTrue(self.adm.cancel_job(ADMIN, jid, "hold"))
        self.assertEqual(self.svc.get(pid)["status"], "APPROVED")

    def test_resolve_uncertain_sent_and_unsent(self):
        # sent: operator confirms the real message id from the channel
        pid, _ = approved_publication(self.conn, self.c)
        self.svc.enqueue_now(ADMIN, pid)
        worker.process_due(self.conn, TelegramPublisher(FakeClient(["timeout"]), PREMIUM_CID), self.c)
        tid = self.conn.execute("SELECT target_id FROM pub_target WHERE publication_id=?", (pid,)).fetchone()[0]
        with self.assertRaises(PublishingError):
            self.adm.retry_job(ADMIN, self.conn.execute("SELECT job_id FROM pub_job WHERE publication_id=?", (pid,)).fetchone()[0])
        self.assertTrue(self.adm.resolve_uncertain(ADMIN, tid, "sent", message_id=777))
        self.assertEqual(self.svc.get(pid)["status"], "PUBLISHED")
        # unsent: back to pending, admin retries
        pid2, _ = approved_publication(self.conn, self.c)
        self.svc.enqueue_now(ADMIN, pid2)
        worker.process_due(self.conn, TelegramPublisher(FakeClient(["timeout"]), PREMIUM_CID), self.c)
        tid2 = self.conn.execute("SELECT target_id FROM pub_target WHERE publication_id=?", (pid2,)).fetchone()[0]
        self.assertTrue(self.adm.resolve_uncertain(ADMIN, tid2, "unsent"))
        jid2 = self.conn.execute("SELECT job_id FROM pub_job WHERE publication_id=?", (pid2,)).fetchone()[0]
        self.conn.execute("UPDATE pub_job SET status='FAILED' WHERE job_id=?", (jid2,))  # operator then requeues
        self.assertTrue(self.adm.retry_job(ADMIN, jid2))
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(self.svc.get(pid2)["status"], "PUBLISHED")
        self.assertEqual(len(client.calls), 1)

    def test_unauthorized_admin_access_is_refused_and_audited(self):
        for call in (lambda: self.adm.pending_approvals(1), lambda: self.adm.failures("nope"),
                     lambda: self.adm.cancel_job(1, 1), lambda: self.adm.channel_config(2, self.c)):
            with self.assertRaises(PermissionError):
                call()
        rows = self.conn.execute("SELECT * FROM pub_history WHERE event_type='UNAUTHORIZED_ADMIN_ACTION'").fetchall()
        self.assertEqual(len(rows), 4)

    def test_history_and_corrections_views(self):
        pid, _ = approved_publication(self.conn, self.c)
        h = self.adm.publication_history(ADMIN, pid)
        self.assertTrue(any(r["event_type"] == "APPROVED" for r in h))
        self.assertEqual(self.adm.corrections(ADMIN), [])
        cfg_view = self.adm.channel_config(ADMIN, self.c)
        self.assertNotIn(PREMIUM_CID, str(cfg_view))
        self.assertTrue(cfg_view["premium_channel_configured"])


if __name__ == "__main__":
    unittest.main()
