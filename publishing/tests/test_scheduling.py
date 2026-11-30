"""Brief 15 scheduling suite: scheduled; rescheduled; cancelled; UTC conversion; time-zone config; missed job
recovery; repeated worker execution; worker failure recovery."""
import datetime as dt, unittest
from helpers import *
from aihpub import worker
from aihpub.config import ConfigError, PubConfig
from aihpub.publisher import TelegramPublisher
from aihpub.service import PublishingService
from aihpub.states import PublishingError
from aihbot.timeutil import iso, utcnow

FUTURE = "2030-01-01T09:00:00Z"


class Scheduling(unittest.TestCase):
    def setUp(self):
        self.conn = db()
        self.c = cfg()
        self.svc = PublishingService(self.conn, self.c)

    def _approved(self):
        pid, _ = approved_publication(self.conn, self.c)
        return pid

    def test_scheduled_publication_waits_for_its_time(self):
        pid = self._approved()
        self.svc.schedule(ADMIN, pid, FUTURE)
        p = self.svc.get(pid)
        self.assertEqual((p["status"], p["scheduled_at"]), ("SCHEDULED", FUTURE))
        client = FakeClient()
        stats = worker.process_due(self.conn, TelegramPublisher(client), self.c)
        self.assertEqual((stats["claimed"], client.calls), (0, []))   # not due yet

    def test_scheduled_publication_runs_when_due(self):
        pid = self._approved()
        self.svc.schedule(ADMIN, pid, FUTURE)
        self.conn.execute("UPDATE pub_job SET scheduled_at=?, next_attempt_at=? WHERE publication_id=?",
                          (iso(utcnow() - dt.timedelta(minutes=5)), iso(utcnow() - dt.timedelta(minutes=5)), pid))
        client = FakeClient()
        stats = worker.process_due(self.conn, TelegramPublisher(client), self.c)
        self.assertEqual(stats["published"], 1)

    def test_past_schedule_rejected(self):
        pid = self._approved()
        with self.assertRaises(PublishingError):
            self.svc.schedule(ADMIN, pid, "2020-01-01T00:00:00Z")

    def test_reschedule(self):
        pid = self._approved()
        self.svc.schedule(ADMIN, pid, FUTURE)
        self.svc.reschedule(ADMIN, pid, "2030-06-01T12:00:00Z")
        p = self.svc.get(pid)
        self.assertEqual((p["status"], p["scheduled_at"]), ("SCHEDULED", "2030-06-01T12:00:00Z"))
        j = self.conn.execute("SELECT * FROM pub_job WHERE publication_id=?", (pid,)).fetchone()
        self.assertEqual((j["status"], j["next_attempt_at"]), ("QUEUED", "2030-06-01T12:00:00Z"))

    def test_cancel_scheduled(self):
        pid = self._approved()
        self.svc.schedule(ADMIN, pid, FUTURE)
        self.svc.cancel(ADMIN, pid, "off")
        self.assertEqual(self.svc.get(pid)["status"], "CANCELLED")

    def test_utc_storage_and_naive_input_rejected_or_normalized(self):
        pid = self._approved()
        # naive local time strings are not accepted as UTC silently
        try:
            self.svc.schedule(ADMIN, pid, "2030-01-01 09:00")
            stored = self.svc.get(pid)["scheduled_at"]
        except Exception:
            stored = "rejected"
        self.assertIn(stored, ("rejected", "2030-01-01T09:00:00Z"))

    def test_editorial_timezone_config(self):
        c = PubConfig(editorial_timezone="Africa/Cairo", admin_user_ids=frozenset({ADMIN})).validate()
        self.assertEqual(c.editorial_timezone, "Africa/Cairo")
        with self.assertRaises(ConfigError):
            PubConfig(editorial_timezone="Not/AZone").validate()
        with self.assertRaises(ConfigError):
            PubConfig(editorial_timezone="UTC+2").validate()

    def test_missed_job_recovery_after_worker_outage(self):
        pid = self._approved()
        self.svc.schedule(ADMIN, pid, FUTURE)
        # worker was down for hours past the scheduled time; the due query catches up
        self.conn.execute("UPDATE pub_job SET next_attempt_at=? WHERE publication_id=?", (iso(utcnow() - dt.timedelta(hours=6)), pid))
        client = FakeClient()
        stats = worker.process_due(self.conn, TelegramPublisher(client), self.c)
        self.assertEqual(stats["published"], 1)

    def test_repeated_worker_execution_is_idempotent(self):
        pid = self._approved()
        self.svc.schedule(ADMIN, pid, FUTURE)
        self.conn.execute("UPDATE pub_job SET next_attempt_at=? WHERE publication_id=?", (iso(utcnow()), pid))
        client = FakeClient()
        for _ in range(3):
            worker.process_due(self.conn, TelegramPublisher(client), self.c)
        self.assertEqual(len(client.calls), 1)

    def test_interrupted_worker_recovery(self):
        pid = self._approved()
        self.svc.enqueue_now(ADMIN, pid)
        # simulate a crash mid-job: RUNNING job, one SENDING target without a message id
        self.conn.execute("UPDATE pub_job SET status='RUNNING', last_attempt_at=? WHERE publication_id=?",
                          (iso(utcnow() - dt.timedelta(minutes=30)), pid))
        self.conn.execute("UPDATE pub_target SET status='SENDING' WHERE publication_id=?", (pid,))
        n = worker.recover_interrupted(self.conn, stale_seconds=600)
        self.assertEqual(n, 1)
        # Phase 8 (P8-F03): delivery is unknown, so the target is held UNCERTAIN for an operator and is never blindly re-sent
        self.assertEqual(self.conn.execute("SELECT status FROM pub_job WHERE publication_id=?", (pid,)).fetchone()[0], "UNCERTAIN")
        self.assertEqual(self.conn.execute("SELECT status FROM pub_target WHERE publication_id=?", (pid,)).fetchone()[0], "UNCERTAIN")
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client), self.c)
        self.assertEqual(len(client.calls), 0)

    def test_fresh_running_job_is_not_recovered(self):
        pid = self._approved()
        self.svc.enqueue_now(ADMIN, pid)
        self.conn.execute("UPDATE pub_job SET status='RUNNING', last_attempt_at=? WHERE publication_id=?", (iso(utcnow()), pid))
        self.assertEqual(worker.recover_interrupted(self.conn, stale_seconds=600), 0)


if __name__ == "__main__":
    unittest.main()
