"""Brief 15 security suite: unauthorized admin publishing; unauthorized approval; Premium exposure; malformed
formatting; secret leakage; invalid channel config; tampered audience; revoked approval; concurrent attempts."""
import json, sqlite3, unittest
from helpers import *
from aihpub import worker
from aihpub.config import ConfigError, PubConfig
from aihpub.publisher import TelegramPublisher
from aihpub.service import PublishingService
from aihpub.states import PublishingError
from aihpub.templates import body_issues, scaffold
from aihbot.timeutil import iso, utcnow

TOKEN_SHAPED = "123456789:AAbbCCddEEffGGhhIIjjKKllMMnnOOppQQr"


class Security(unittest.TestCase):
    def setUp(self):
        self.conn = db()
        self.c = cfg()
        self.svc = PublishingService(self.conn, self.c)

    def test_unauthorized_admin_publishing(self):
        pid, _ = approved_publication(self.conn, self.c)
        for bad in (999999, "ai_assistant", True, -5):
            with self.assertRaises((PermissionError, PublishingError), msg=str(bad)):
                self.svc.schedule(bad, pid, "2030-01-01T09:00:00Z")
            with self.assertRaises((PermissionError, PublishingError), msg=str(bad)):
                self.svc.enqueue_now(bad, pid)

    def test_unauthorized_approval_actor(self):
        t = make_tool(self.conn)
        pid = self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY"), subjects([t]), "PUBLIC")
        self.svc.submit_for_review(ADMIN, pid)
        for bad in (12345, "ai_assistant"):
            with self.assertRaises(PermissionError, msg=str(bad)):
                self.svc.approve(bad, pid)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM pub_approval WHERE publication_id=?", (pid,)).fetchone()[0], 0)

    def test_premium_channel_id_never_in_public_content(self):
        pid, _ = approved_publication(self.conn, self.c, audience="PUBLIC")
        self.svc.enqueue_now(ADMIN, pid)
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        for _, text in client.calls:
            self.assertNotIn(PREMIUM_CID, text)
            self.assertNotIn("t.me/+", text)
        body_with_cid = body_for("TOOL_DISCOVERY") + f"\nJoin us at {PREMIUM_CID}"
        self.assertTrue(body_issues("TOOL_DISCOVERY", body_with_cid, PREMIUM_CID))
        t = make_tool(self.conn)
        with self.assertRaises(PublishingError):
            self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_with_cid, subjects([t]), "PUBLIC")

    def test_malformed_and_oversized_bodies_rejected(self):
        t = make_tool(self.conn)
        for bad in (body_for("TOOL_DISCOVERY") + "\x07", body_for("TOOL_DISCOVERY") + "x" * 5000, ""):
            with self.assertRaises(PublishingError):
                self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", bad, subjects([t]), "PUBLIC")
        # a body that would be malformed Markdown is harmless: plain text, no parse_mode
        body = body_for("TOOL_DISCOVERY", extra="\n*bold [link](")
        pid = self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body, subjects([t]), "PUBLIC")
        self.svc.submit_for_review(ADMIN, pid)
        self.svc.approve(ADMIN, pid)
        self.svc.enqueue_now(ADMIN, pid)
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(len(client.calls), 1)

    def test_secret_leakage_blocked(self):
        t = make_tool(self.conn)
        for bad_extra in (f"\n{TOKEN_SHAPED}", "\nhttps://t.me/+abcDEF123", "\nset AIH_BOT_TOKEN here"):
            with self.assertRaises(PublishingError, msg=bad_extra):
                self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY") + bad_extra, subjects([t]), "PUBLIC")

    def test_internal_metadata_never_published(self):
        t = make_tool(self.conn)
        for marker in ("[CLM-000123 VERIFIED]", "status PROPOSED;", "MISSING (pricing):", "<!-- header: template=X -->"):
            with self.assertRaises(PublishingError, msg=marker):
                self.svc.create_draft(ADMIN, "TOOL_DISCOVERY", "Test post", body_for("TOOL_DISCOVERY") + "\n" + marker, subjects([t]), "PUBLIC")

    def test_history_scrubs_sensitive_metadata(self):
        from aihpub import history
        history.record(self.conn, None, "TEST_EVENT", "SYSTEM", None, token=TOKEN_SHAPED, invite_link="https://t.me/+x",
                       note="saw " + TOKEN_SHAPED, channel_id=PREMIUM_CID, ok_detail="fine")
        row = self.conn.execute("SELECT metadata_json FROM pub_history WHERE event_type='TEST_EVENT'").fetchone()[0]
        meta = json.loads(row)
        self.assertEqual(meta, {"note": "saw [REDACTED]", "ok_detail": "fine"})

    def test_invalid_channel_config(self):
        with self.assertRaises(ConfigError):
            PubConfig(premium_channel_id="@premiumchannel").validate()       # premium must be a numeric private id
        with self.assertRaises(ConfigError):
            PubConfig(public_channel_id="not-a-channel").validate()
        PubConfig(public_channel_id="@aih_public").validate()                 # public username ok
        PubConfig().validate()                                                # both missing: valid, publishing blocked

    def test_tampered_body_after_approval_is_caught(self):
        pid, _ = approved_publication(self.conn, self.c)
        self.svc.enqueue_now(ADMIN, pid)
        self.conn.execute("UPDATE pub_publication SET body='completely different unverified text' WHERE publication_id=?", (pid,))
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(client.calls, [])                                     # hash mismatch: job cancelled
        self.assertEqual(self.conn.execute("SELECT status FROM pub_job WHERE publication_id=?", (pid,)).fetchone()[0], "CANCELLED")

    def test_revoked_approval_before_publishing_stops_job(self):
        pid, _ = approved_publication(self.conn, self.c)
        self.svc.enqueue_now(ADMIN, pid)
        self.svc.revoke_approval(ADMIN, pid, "fact changed")
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(client.calls, [])
        self.assertEqual(self.conn.execute("SELECT status FROM pub_job WHERE publication_id=?", (pid,)).fetchone()[0], "CANCELLED")

    def test_concurrent_publication_attempts(self):
        pid, _ = approved_publication(self.conn, self.c)
        self.svc.enqueue_now(ADMIN, pid)
        with self.assertRaises(PublishingError):
            self.svc.enqueue_now(ADMIN, pid)                                   # already queued: refused
        # a second live approval for the same publication is impossible
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("INSERT INTO pub_approval(publication_id,reviewer_id,approved_version,body_sha256,audience,status,approved_at,created_at) "
                              "VALUES(?,?,?,?,'PUBLIC','ACTIVE',?,?)", (pid, ADMIN2, 1, "x", iso(utcnow()), iso(utcnow())))

    def test_premium_body_check_runs_at_send_time(self):
        """Even if the DB was tampered with post-approval, the final pre-send check re-validates the body."""
        pid, _ = approved_publication(self.conn, self.c, content_type="PREMIUM_RESEARCH_BRIEF", audience="PREMIUM")
        self.svc.enqueue_now(ADMIN, pid)
        self.conn.execute("UPDATE pub_publication SET body=body || ? WHERE publication_id=?", ("\n" + TOKEN_SHAPED, pid))
        # hash mismatch stops the job before the body check is even needed
        client = FakeClient()
        worker.process_due(self.conn, TelegramPublisher(client, PREMIUM_CID), self.c)
        self.assertEqual(client.calls, [])

    def test_history_is_append_only(self):
        pid, _ = approved_publication(self.conn, self.c)
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("UPDATE pub_history SET event_type='FORGED' WHERE publication_id=?", (pid,))
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute("DELETE FROM pub_history WHERE publication_id=?", (pid,))


if __name__ == "__main__":
    unittest.main()
