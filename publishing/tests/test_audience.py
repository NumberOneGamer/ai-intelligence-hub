"""Brief 15 audience suite: PUBLIC only to the public channel; PREMIUM only to the Premium channel; missing or
invalid audience BLOCKS (never defaults to PUBLIC); no unauthorized audience override; tampering is caught."""
import datetime as dt, unittest
from helpers import *
from aihpub import worker
from aihpub.publisher import TelegramPublisher
from aihpub.service import PublishingService
from aihpub.states import PublishingError
from aihbot.timeutil import iso, utcnow


def publish_now(conn, c, pid, client=None):
    svc = PublishingService(conn, c)
    svc.enqueue_now(ADMIN, pid)
    client = client or FakeClient()
    worker.process_due(conn, TelegramPublisher(client, c.premium_channel_id), c)
    return client


class Audience(unittest.TestCase):
    def setUp(self):
        self.conn = db()
        self.c = cfg()
        self.svc = PublishingService(self.conn, self.c)

    def test_public_goes_only_to_public_channel(self):
        pid, _ = approved_publication(self.conn, self.c, audience="PUBLIC")
        client = publish_now(self.conn, self.c, pid)
        self.assertEqual([c[0] for c in client.calls], [PUBLIC_CID])
        self.assertEqual(self.svc.get(pid)["status"], "PUBLISHED")

    def test_premium_goes_only_to_premium_channel(self):
        pid, _ = approved_publication(self.conn, self.c, content_type="PREMIUM_RESEARCH_BRIEF", audience="PREMIUM")
        client = publish_now(self.conn, self.c, pid)
        self.assertEqual([c[0] for c in client.calls], [PREMIUM_CID])
        self.assertEqual(self.svc.get(pid)["status"], "PUBLISHED")

    def test_missing_audience_blocks_approval(self):
        t = make_tool(self.conn)
        pid = self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]))  # no audience
        self.svc.submit_for_review(ADMIN, pid)
        with self.assertRaisesRegex(PublishingError, "BLOCKED"):
            self.svc.approve(ADMIN, pid)
        self.assertEqual(self.svc.get(pid)["status"], "EDITORIAL_REVIEW")

    def test_invalid_audience_rejected_at_write(self):
        t = make_tool(self.conn)
        with self.assertRaises(PublishingError):
            self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]), "BOTH")
        pid = self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]))
        with self.assertRaises(PublishingError):
            self.svc.edit(ADMIN, pid, audience="EVERYONE")
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):   # the CHECK constraint is the last line of defence
            self.conn.execute("UPDATE pub_publication SET audience='SPLIT' WHERE publication_id=?", (pid,))

    def test_premium_never_targets_public_even_when_flagged(self):
        t = make_tool(self.conn)
        pid = self.svc.create_draft(ADMIN, "PREMIUM_RESEARCH_BRIEF", "Test post", body_for("PREMIUM_RESEARCH_BRIEF"), subjects([t]), "PREMIUM")
        with self.assertRaises(PublishingError):
            self.svc.edit(ADMIN, pid, also_premium=True)    # PREMIUM + also_premium would leak; refused

    def test_public_may_also_go_to_premium_by_editor_choice(self):
        pid, _ = approved_publication(self.conn, self.c, audience="PUBLIC", also_premium=1)
        client = publish_now(self.conn, self.c, pid)
        self.assertEqual(sorted(c[0] for c in client.calls), sorted([PREMIUM_CID, PUBLIC_CID]))
        tg = self.conn.execute("SELECT target_type,status FROM pub_target WHERE publication_id=? ORDER BY target_type", (pid,)).fetchall()
        self.assertEqual([(r[0], r[1]) for r in tg], [("PREMIUM", "SENT"), ("PUBLIC", "SENT")])

    def test_tampered_audience_after_approval_is_caught(self):
        pid, _ = approved_publication(self.conn, self.c, audience="PUBLIC")
        self.svc.enqueue_now(ADMIN, pid)
        self.conn.execute("UPDATE pub_publication SET audience='PREMIUM' WHERE publication_id=?", (pid,))  # tampering
        self.conn.commit()
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client), self.c)
        self.assertEqual(client.calls, [])                 # approval.audience != publication.audience: job cancelled, nothing sent
        self.assertEqual(self.conn.execute("SELECT status FROM pub_job WHERE publication_id=?", (pid,)).fetchone()[0], "CANCELLED")
        self.assertEqual(self.svc.get(pid)["status"], "EDITORIAL_REVIEW")

    def test_premium_blocked_without_premium_channel(self):
        c2 = cfg(premium_channel_id="")
        svc2 = PublishingService(self.conn, c2)
        t = make_tool(self.conn)
        pid = svc2.create_draft(ADMIN, "PREMIUM_RESEARCH_BRIEF", "Test post", body_for("PREMIUM_RESEARCH_BRIEF"), subjects([t]), "PREMIUM")
        svc2.submit_for_review(ADMIN, pid)
        svc2.approve(ADMIN, pid)
        with self.assertRaisesRegex(PublishingError, "not configured"):
            svc2.enqueue_now(ADMIN, pid)

    def test_public_works_without_premium_channel(self):
        c2 = cfg(premium_channel_id="")
        svc2 = PublishingService(self.conn, c2)
        t = make_tool(self.conn)
        pid = svc2.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]), "PUBLIC")
        svc2.submit_for_review(ADMIN, pid)
        svc2.approve(ADMIN, pid)
        svc2.enqueue_now(ADMIN, pid)
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client), c2)
        self.assertEqual([c[0] for c in client.calls], [PUBLIC_CID])

    def test_bot_content_service_still_hides_everything_unverified(self):
        """Phase 4 behavior unchanged: premium material and unverified content stay out of bot commands."""
        from aihbot.content import ContentService
        cs = ContentService(self.conn)
        self.assertEqual(cs.count_tools(), 0)
        self.assertEqual(cs.list_workflows().total, 0)
        self.assertIsNone(cs.get_workflow("wf-nope", 12345))


if __name__ == "__main__":
    unittest.main()
