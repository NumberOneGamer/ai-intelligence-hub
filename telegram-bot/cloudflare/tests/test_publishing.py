import asyncio, json, unittest
from fakes import FakeD1, FakeTelegram, Clock, make_config
from aihbot_worker.db import Database
from aihbot_worker.webhook import Webhook
from aihbot_worker.cron import maintain
from aihbot_worker.telegram import TelegramError

OWNER = 7869419524


def run(c):
    return asyncio.run(c)


class T(unittest.TestCase):
    def setUp(self):
        self.raw, self.clock, self.tg = FakeD1(), Clock(), FakeTelegram()
        self.h = {"x-telegram-bot-api-secret-token": "s3cret-value"}
        self.n = 0
        self.over = dict(OWNER_TELEGRAM_ID=str(OWNER), PUBLIC_CHANNEL_ID="-100PUBLIC", PREMIUM_CHANNEL_ID="-100PREMIUM")

    def cfg(self, **o):
        return make_config(**dict(self.over, **o))

    def say(self, text, uid=OWNER, **o):
        self.n += 1
        w = Webhook(Database(self.raw), self.tg, self.cfg(**o), self.clock)
        return run(w.handle("POST", self.h, json.dumps({"update_id": self.n, "message": {"message_id": 1, "from": {"id": uid}, "chat": {"id": uid, "type": "private"}, "text": text}})))

    def cron(self, **o):
        return run(maintain(Database(self.raw), self.tg, self.cfg(**o), self.clock))

    def last(self):
        return [p for m, p in self.tg.calls if m == "sendMessage"][-1]["text"]

    def q(self, sql, p=()):
        cur = self.raw.c.execute(sql, p)
        return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]

    def seed(self, slug="zeta", status="PUBLISHED"):
        self.raw.c.execute("INSERT INTO tool(tool_id,name,slug,official_website_url,primary_category,verification_status,editorial_status,record_json) VALUES(?,?,?,?,?,?,?,?)",
                           ("t-" + slug, slug.title(), slug, "https://example.com", "writing", "VERIFIED", status, json.dumps({"pricing_model": "FREE"})))
        for i, (fp, st) in enumerate((("description", "A writing helper."), ("free_plan_available", "Has a free plan."))):
            self.raw.c.execute("INSERT INTO claim(claim_id,tool_id,field_path,statement,state,verified_at) VALUES(?,?,?,?, 'VERIFIED', '2026-11-30T00:00:00Z')", ("c%s%d" % (slug, i), "t-" + slug, fp, st))

    def sends_to(self, chat):
        return [p for m, p in self.tg.calls if m == "sendMessage" and p["chat_id"] == chat]

    def doc(self, slug, key, body, status="QUEUED"):
        self.raw.c.execute("INSERT INTO pub_post(subject_slug,channel_key,body,status,created_by,approved_by,approved_at,created_at,updated_at) VALUES(?,?,?,?,0,0,?,?,?)",
                           (slug, key, body, status, "2026-12-01T00:00:00Z", "2026-12-01T00:00:00Z", "2026-12-01T00:00:00Z"))

    def test_written_guide_sent_as_stored_html_to_premium_only(self):
        self.doc("doc-test", "premium", "<b>Guide</b>\nStep one")
        self.cron(PUB_ENABLED="true")
        self.assertEqual(self.sends_to("-100PUBLIC"), [])
        self.assertEqual(self.sends_to("-100PREMIUM")[0]["text"], "<b>Guide</b>\nStep one")
        self.assertEqual(self.q("SELECT status FROM pub_post")[0]["status"], "PUBLISHED")

    def test_invalid_stored_guide_is_not_sent(self):
        self.doc("doc-bad", "premium", "<b>unclosed")
        self.cron(PUB_ENABLED="true")
        self.assertEqual(self.sends_to("-100PREMIUM"), [])
        self.assertEqual(self.q("SELECT status FROM pub_post")[0]["status"], "FAILED")

    def test_old_approval_backlog_still_respects_daily_cap(self):
        for i in range(5):
            self.doc("doc-old%d" % i, "public", "<b>x%d</b>" % i)
        for _ in range(6):
            self.cron(PUB_ENABLED="true")
        self.assertEqual(len(self.sends_to("-100PUBLIC")), 3)
        self.assertEqual(self.q("SELECT count(*) n FROM pub_post WHERE status='QUEUED'")[0]["n"], 2)

    def test_daily_cap_is_per_channel(self):
        self.over["PUB_DAILY_CAP"] = "1"
        self.doc("doc-p1", "public", "<b>a</b>"); self.doc("doc-p2", "public", "<b>b</b>"); self.doc("doc-m1", "premium", "<b>c</b>")
        for _ in range(3):
            self.cron(PUB_ENABLED="true", PUB_DAILY_CAP="1")
        self.assertEqual(len(self.sends_to("-100PUBLIC")), 1)
        self.assertEqual(len(self.sends_to("-100PREMIUM")), 1)

    def test_dry_run_sends_nothing_public(self):
        self.seed()
        self.say("/dryrun zeta public")
        self.assertIn("DRY RUN", self.last())
        self.assertEqual(self.sends_to("-100PUBLIC"), [])
        self.assertEqual(self.q("SELECT count(*) n FROM pub_post")[0]["n"], 0)

    def test_ineligible_tool_cannot_be_drafted(self):
        self.seed("raw", status="RESEARCHING")
        self.say("/post raw public")
        self.assertIn("not eligible", self.last())
        self.say("/post nothere premium")
        self.assertIn("not eligible", self.last())
        self.assertEqual(self.q("SELECT count(*) n FROM pub_post")[0]["n"], 0)

    def test_stranger_cannot_post(self):
        self.seed()
        self.say("/post zeta public", uid=111)
        self.assertEqual(self.q("SELECT count(*) n FROM pub_post")[0]["n"], 0)

    def test_disabled_by_default_nothing_sent(self):
        self.seed()
        self.say("/post zeta public"); self.say("/approve 1")
        self.cron()
        self.assertEqual(self.sends_to("-100PUBLIC"), [])
        self.assertEqual(self.q("SELECT status FROM pub_post")[0]["status"], "QUEUED")

    def test_enabled_sends_once_and_logs_message_id(self):
        self.seed()
        self.say("/post zeta public"); self.say("/approve 1")
        self.cron(PUB_ENABLED="true"); self.cron(PUB_ENABLED="true")
        self.assertEqual(len(self.sends_to("-100PUBLIC")), 1)
        p = self.q("SELECT * FROM pub_post")[0]
        self.assertEqual(p["status"], "PUBLISHED"); self.assertIsNotNone(p["message_id"])
        self.say("/publog"); self.assertIn("PUBLISHED", self.last())

    def test_draft_not_sent_without_approval(self):
        self.seed()
        self.say("/post zeta public")
        self.cron(PUB_ENABLED="true")
        self.assertEqual(self.sends_to("-100PUBLIC"), [])

    def test_withdrawn_tool_not_sent(self):
        self.seed()
        self.say("/post zeta public"); self.say("/approve 1")
        self.raw.c.execute("UPDATE tool SET editorial_status='RESEARCHING'")
        self.cron(PUB_ENABLED="true")
        self.assertEqual(self.sends_to("-100PUBLIC"), [])
        self.assertEqual(self.q("SELECT status FROM pub_post")[0]["status"], "FAILED")

    def test_unknown_outcome_not_retried(self):
        self.seed()
        self.say("/post zeta public"); self.say("/approve 1")
        self.tg.fail["sendMessage"] = TelegramError(502, "bad gateway")
        # only the channel send should fail: owner replies also use sendMessage, so cron runs with owner replies not needed
        self.cron(PUB_ENABLED="true")
        self.tg.fail = {}
        self.assertEqual(self.q("SELECT status FROM pub_post")[0]["status"], "UNKNOWN")
        self.cron(PUB_ENABLED="true")
        self.assertEqual(len(self.sends_to("-100PUBLIC")), 1)

    def test_unpublish_deletes_message(self):
        self.seed()
        self.say("/post zeta premium"); self.say("/approve 1")
        self.cron(PUB_ENABLED="true")
        self.assertEqual(len(self.sends_to("-100PREMIUM")), 1)
        self.say("/unpublish 1")
        self.assertIn("deleteMessage", self.tg.methods())
        self.assertEqual(self.q("SELECT status FROM pub_post")[0]["status"], "UNPUBLISHED")

    def test_duplicate_live_post_refused_and_daily_cap(self):
        for s in ("a", "b", "c", "d"):
            self.seed(s)
        self.say("/post a public"); self.say("/post a public")
        self.assertIn("already exists", self.last())
        for i, s in enumerate(("b", "c", "d"), start=2):
            self.say("/post %s public" % s)
        for i in (1, 2, 3, 4):
            self.say("/approve %d" % i)
        for _ in range(5):
            self.cron(PUB_ENABLED="true", PUB_DAILY_CAP="3")
        self.assertEqual(len(self.sends_to("-100PUBLIC")), 3)


if __name__ == "__main__":
    unittest.main()
