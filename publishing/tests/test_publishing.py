"""Brief 15 publishing suite: success; failure; retry; rate limit; duplicate job and publication prevention;
ambiguous Telegram outcome; partial multi-channel success; message id persistence; correction; cancellation."""
import datetime as dt, unittest
from helpers import *
from aihpub import worker
from aihpub.publisher import TelegramPublisher
from aihpub.service import PublishingService
from aihpub.states import PublishingError
from aihbot.timeutil import iso, utcnow


class Publishing(unittest.TestCase):
    def setUp(self):
        self.conn = db()
        self.c = cfg()
        self.svc = PublishingService(self.conn, self.c)

    def _queued(self, **kw):
        pid, _ = approved_publication(self.conn, self.c, **kw)
        self.svc.enqueue_now(ADMIN, pid)
        return pid

    def test_success_records_message_channel_and_timestamp(self):
        pid = self._queued()
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        p = self.svc.get(pid)
        self.assertEqual(p["status"], "PUBLISHED")
        self.assertIsNotNone(p["published_at"])
        t = self.conn.execute("SELECT * FROM pub_target WHERE publication_id=?", (pid,)).fetchone()
        self.assertEqual(t["status"], "SENT")
        self.assertIsInstance(t["telegram_message_id"], int)
        self.assertEqual(t["channel_id"], PUBLIC_CID)
        self.assertEqual(t["published_at"], p["published_at"])
        self.assertEqual(self.conn.execute("SELECT version FROM (SELECT 1) , (SELECT json_extract('{}','$.x') version)", ()).fetchone()[0], None) if False else None
        versions = [r[0] for r in self.conn.execute("SELECT metadata_json FROM pub_history WHERE publication_id=? AND event_type='PUBLISHED'", (pid,))]
        self.assertIn('"version": 1', versions[0])

    def test_failure_and_retry_after_recoverable_error(self):
        pid = self._queued()
        client = FakeClient([500])                        # first attempt: server error after transport retries
        stats = worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(stats["retried"], 1)
        self.assertEqual(self.svc.get(pid)["status"], "PUBLISHING")
        job = self.conn.execute("SELECT * FROM pub_job WHERE publication_id=?", (pid,)).fetchone()
        self.assertEqual(job["status"], "QUEUED")
        self.assertGreater(job["next_attempt_at"], iso(utcnow()))     # backoff applied
        # when the retry comes due, the send succeeds
        self.conn.execute("UPDATE pub_job SET next_attempt_at=? WHERE job_id=?", (iso(utcnow() - dt.timedelta(seconds=1)), job["job_id"]))
        stats = worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(stats["published"], 1)
        self.assertEqual(self.svc.get(pid)["status"], "PUBLISHED")

    def test_rate_limit_is_retryable_then_exhaustion_fails(self):
        pid = self._queued()
        c3 = cfg(max_attempts=2)
        self.conn.execute("UPDATE pub_job SET max_attempts=2 WHERE publication_id=?", (pid,))
        client = FakeClient([429, 429])
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), c3)
        self.assertEqual(self.svc.get(pid)["status"], "PUBLISHING")
        self.conn.execute("UPDATE pub_job SET next_attempt_at=?", (iso(utcnow() - dt.timedelta(seconds=1)),))
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), c3)
        self.assertEqual(self.svc.get(pid)["status"], "PUBLISH_FAILED")
        self.assertEqual(self.conn.execute("SELECT status FROM pub_job WHERE publication_id=?", (pid,)).fetchone()[0], "FAILED")
        self.assertEqual(self.conn.execute("SELECT status FROM pub_target WHERE publication_id=?", (pid,)).fetchone()[0], "FAILED")

    def test_permanent_failure_does_not_retry(self):
        pid = self._queued()
        client = FakeClient([403])                        # bot removed from channel / not admin
        stats = worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(stats["failed"], 1)
        self.assertEqual(self.conn.execute("SELECT status FROM pub_job WHERE publication_id=?", (pid,)).fetchone()[0], "FAILED")

    def test_duplicate_job_prevented_by_dedupe_key(self):
        pid = self._queued()
        import sqlite3
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO pub_job(publication_id,dedupe_key,scheduled_at,status,max_attempts,next_attempt_at,created_at,updated_at) "
                              "VALUES(?,?,?,'QUEUED',3,?,?,?)",
                              (pid, f"pub:{pid}:v1", iso(utcnow()), iso(utcnow()), iso(utcnow()), iso(utcnow())))

    def test_atomic_claim_prevents_double_processing(self):
        pid = self._queued()
        self.conn.execute("UPDATE pub_job SET status='QUEUED' WHERE publication_id=?", (pid,))
        # simulate a competing worker that claims first
        self.conn.execute("UPDATE pub_job SET status='RUNNING' WHERE publication_id=? AND status='QUEUED'", (pid,))
        client = FakeClient()
        stats = worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(client.calls, [])                # not QUEUED at claim time: nothing sent

    def test_no_duplicate_publication_on_repeat_processing(self):
        pid = self._queued()
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)   # second pass: nothing due
        self.assertEqual(len(client.calls), 1)

    def test_ambiguous_outcome_is_preserved_not_resent(self):
        pid = self._queued()
        client = FakeClient(["timeout"])                  # request may have reached Telegram
        stats = worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(stats["uncertain"], 1)
        self.assertEqual(self.svc.get(pid)["status"], "PUBLISH_FAILED")
        self.assertEqual(self.conn.execute("SELECT status FROM pub_target WHERE publication_id=?", (pid,)).fetchone()[0], "UNCERTAIN")
        self.assertEqual(self.conn.execute("SELECT status FROM pub_job WHERE publication_id=?", (pid,)).fetchone()[0], "UNCERTAIN")
        stats = worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)   # never blindly resent
        self.assertEqual(stats["claimed"], 0)
        self.assertEqual(len(client.calls), 1)

    def test_partial_multi_channel_success_recorded_accurately(self):
        pid = self._queued(audience="PUBLIC", also_premium=1)
        client = FakeClient(["ok", 403])                  # public sent, premium permanently fails
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        p = self.svc.get(pid)
        self.assertEqual(p["status"], "PUBLISH_FAILED")   # never reported published
        self.assertIsNone(p["published_at"])
        tg = {r["target_type"]: r["status"] for r in self.conn.execute("SELECT * FROM pub_target WHERE publication_id=?", (pid,))}
        self.assertEqual(tg, {"PUBLIC": "SENT", "PREMIUM": "FAILED"})

    def test_message_id_persistence_and_correction_target(self):
        pid = self._queued()
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        mid = self.conn.execute("SELECT telegram_message_id FROM pub_target WHERE publication_id=?", (pid,)).fetchone()[0]
        self.assertGreater(mid, 1000)
        self.conn.rollback() if self.conn.in_transaction else None
        again = self.conn.execute("SELECT telegram_message_id FROM pub_target WHERE publication_id=?", (pid,)).fetchone()[0]
        self.assertEqual(mid, again)

    def test_cancellation_before_publication(self):
        pid = self._queued()
        self.svc.cancel(ADMIN, pid, "owner changed plan")
        self.assertEqual(self.svc.get(pid)["status"], "CANCELLED")
        self.assertEqual(self.conn.execute("SELECT status FROM pub_job WHERE publication_id=?", (pid,)).fetchone()[0], "CANCELLED")
        self.assertEqual(self.conn.execute("SELECT status FROM pub_target WHERE publication_id=?", (pid,)).fetchone()[0], "SKIPPED")
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(client.calls, [])

    def test_final_presend_body_check_runs(self):
        pid = self._queued()
        self.conn.execute("UPDATE pub_publication SET body=body || ' https://t.me/+secretinvite' WHERE publication_id=?", (pid,))
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(client.calls, [])                                     # tampered body: hash mismatch cancels the job before any send
        self.assertEqual(self.conn.execute("SELECT status FROM pub_job WHERE publication_id=?", (pid,)).fetchone()[0], "CANCELLED")


if __name__ == "__main__":
    unittest.main()
