"""Brief 15: content correction workflow; flag-pause-correct-retract; history preserved."""
import unittest
from helpers import *
from aihpub import worker
from aihpub.corrections import CorrectionService
from aihpub.publisher import TelegramPublisher
from aihpub.service import PublishingService
from aihpub.states import PublishingError


class Corrections(unittest.TestCase):
    def setUp(self):
        self.conn = db()
        self.c = cfg()
        self.svc = PublishingService(self.conn, self.c)
        self.cs = CorrectionService(self.conn, self.svc)

    def _published(self, tools=None):
        pid, _ = approved_publication(self.conn, self.c, tools=tools)
        self.svc.enqueue_now(ADMIN, pid)
        worker.process_due(self.conn, TelegramPublisher(FakeClient(), PREMIUM_CID), self.c)
        return pid

    def test_correction_records_previous_and_corrected_version(self):
        pid = self._published()
        cid = self.cs.correct(ADMIN, pid, "pricing changed", new_body=body_for("TOOL_DISCOVERY", extra="\nUpdated cost note."))
        corr = self.conn.execute("SELECT * FROM pub_correction WHERE correction_id=?", (cid,)).fetchone()
        self.assertEqual((corr["previous_version"], corr["corrected_version"], corr["action"]), (1, 2, "EDIT_TELEGRAM"))
        p = self.svc.get(pid)
        self.assertEqual((p["content_version"], p["approval_status"], p["status"]), (2, "INVALIDATED", "DRAFT_UNPUBLISHED"))
        old = self.conn.execute("SELECT count(*) FROM pub_history WHERE publication_id=?", (pid,)).fetchone()[0]
        self.assertGreater(old, 3)                       # original history intact

    def test_flag_pauses_related_scheduled_content(self):
        t = make_tool(self.conn)
        pid = self._published(tools=[t])
        other, _ = approved_publication(self.conn, self.c, tools=[t])
        self.svc.schedule(ADMIN, other, "2030-01-01T09:00:00Z")
        unrelated_tool = make_tool(self.conn)
        unrelated, _ = approved_publication(self.conn, self.c, tools=[unrelated_tool])
        self.svc.schedule(ADMIN, unrelated, "2030-01-01T09:00:00Z")
        paused = self.cs.flag_and_pause(ADMIN, pid, "vendor discontinued the free plan")
        self.assertEqual(paused, 1)
        self.assertEqual(self.svc.get(other)["status"], "CANCELLED")
        self.assertEqual(self.svc.get(unrelated)["status"], "SCHEDULED")

    def test_apply_edit_pushes_correction_to_sent_targets(self):
        pid = self._published()
        self.cs.correct(ADMIN, pid, "fixed a wrong price", new_body=body_for("TOOL_DISCOVERY", extra="\nCorrected price."))
        client = FakeClient()
        outcomes = self.cs.apply_edit(ADMIN, pid, TelegramPublisher(client, PREMIUM_CID))
        self.assertEqual([o["outcome"] for o in outcomes], ["SENT"])
        mid = self.conn.execute("SELECT telegram_message_id FROM pub_target WHERE publication_id=?", (pid,)).fetchone()[0]
        self.assertEqual(client.edits[0][:2], (PUBLIC_CID, mid))
        corr = self.conn.execute("SELECT status FROM pub_correction WHERE publication_id=?", (pid,)).fetchone()[0]
        self.assertEqual(corr, "DONE")

    def test_retract_archives_and_preserves_history(self):
        pid = self._published()
        self.cs.retract(ADMIN, pid, "claim turned out wrong")
        p = self.svc.get(pid)
        self.assertEqual(p["status"], "ARCHIVED")
        events = [r[0] for r in self.conn.execute("SELECT event_type FROM pub_history WHERE publication_id=? ORDER BY history_id", (pid,))]
        self.assertIn("PUBLISHED", events)
        self.assertIn("RETRACTED", events)

    def test_correction_requires_admin(self):
        pid = self._published()
        with self.assertRaises(PermissionError):
            self.cs.correct(999999, pid, "x")


if __name__ == "__main__":
    unittest.main()
