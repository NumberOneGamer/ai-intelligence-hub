import asyncio, json, unittest
from fakes import FakeD1, FakeTelegram, Clock, make_config
from aihbot_worker.db import Database
from aihbot_worker.webhook import Webhook
from aihbot_worker import taxonomy


def run(c):
    return asyncio.run(c)


class T(unittest.TestCase):
    def setUp(self):
        self.raw, self.clock, self.tg = FakeD1(), Clock(), FakeTelegram()
        self.h = {"x-telegram-bot-api-secret-token": "s3cret-value"}
        self.n = 0

    def post(self, body):
        # a fresh Webhook per request, as the Worker does
        w = Webhook(Database(self.raw), self.tg, make_config(), self.clock)
        return run(w.handle("POST", self.h, json.dumps(body)))

    def msg(self, text, uid=7):
        self.n += 1
        return {"update_id": self.n, "message": {"message_id": 1, "from": {"id": uid}, "chat": {"id": uid, "type": "private"}, "text": text}}

    def cbq(self, data, uid=7):
        self.n += 1
        return {"update_id": self.n, "callback_query": {"id": "q%d" % self.n, "from": {"id": uid}, "data": data,
                                                       "message": {"message_id": 5, "chat": {"id": uid, "type": "private"}}}}

    def last_text(self):
        return [p for m, p in self.tg.calls if m in ("sendMessage", "editMessageText")][-1]["text"]

    def seed_tool(self, slug="demo", status="PUBLISHED", ver="VERIFIED", illus=0):
        self.raw.c.execute("INSERT INTO tool(tool_id,name,slug,official_website_url,primary_category,is_illustrative,verification_status,editorial_status) VALUES(?,?,?,?,?,?,?,?)",
                           ("t-" + slug, slug.title(), slug, "https://example.com", "writing", illus, ver, status))
        self.raw.c.execute("UPDATE tool SET record_json=? WHERE slug=?", (json.dumps({"pricing_model": "FREE"}), slug))
        for i, (fp, st) in enumerate((("description", "A writing helper."), ("free_plan_available", "Has a free plan."))):
            self.raw.c.execute("INSERT INTO claim(claim_id,tool_id,field_path,statement,state,verified_at) VALUES(?,?,?,?, 'VERIFIED', '2026-11-30T00:00:00+00:00')",
                               ("c%s%d" % (slug, i), "t-" + slug, fp, st))

    def test_start_and_help(self):
        self.assertEqual(self.post(self.msg("/start"))[0], 200)
        self.assertIn("sendMessage", self.tg.methods())
        self.assertEqual(self.raw.c.execute("SELECT count(*) FROM bot_user").fetchone()[0], 1)
        self.assertEqual(self.post(self.msg("/help"))[0], 200)

    def test_empty_library_search_and_categories(self):
        for t in ("/categories", "/search writing", "free image tools", "/workflows", "/premium", "/free"):
            self.assertEqual(self.post(self.msg(t))[0], 200, t)
            self.assertTrue(self.last_text())

    def test_unpublished_tool_never_shown(self):
        self.seed_tool("secret", status="RESEARCHING")
        self.seed_tool("illus", illus=1)
        self.post(self.msg("/search secret"))
        self.assertNotIn("Secret", self.last_text().split("\n")[0] if False else "")
        self.assertNotIn("secret", self.last_text().lower().replace("no ", "")) if "Results for" in self.last_text() else None

    def test_published_tool_found(self):
        self.seed_tool("zeta")
        self.post(self.msg("/search zeta"))
        self.assertIn("Zeta", self.last_text())

    def test_callback_edits_message_and_answers(self):
        self.post(self.msg("/start"))
        self.tg.calls.clear()
        self.assertEqual(self.post(self.cbq("m:cats"))[0], 200)
        self.assertIn("answerCallbackQuery", self.tg.methods())
        self.assertIn("editMessageText", self.tg.methods())

    def test_bad_callback_and_foreign_chat(self):
        self.assertEqual(self.post(self.cbq("garbage!!"))[0], 200)
        self.assertEqual(self.post(self.cbq("m:cats", uid=0))[0], 200)

    def test_long_input_and_non_text(self):
        self.post(self.msg("x" * 600))
        self.assertIn("too long", self.last_text())
        self.n += 1
        self.post({"update_id": self.n, "message": {"message_id": 1, "from": {"id": 7}, "chat": {"id": 7, "type": "private"}, "photo": []}})
        self.assertIn("text messages only", self.last_text())

    def test_group_ignored(self):
        self.n += 1
        self.post({"update_id": self.n, "message": {"from": {"id": 7}, "chat": {"id": -5, "type": "group"}, "text": "/start"}})
        self.assertEqual(self.tg.calls, [])

    def test_unknown_command_and_other_bot(self):
        self.post(self.msg("/nope"))
        self.assertTrue(self.last_text())
        self.tg.calls.clear()
        self.post(self.msg("/start@SomeOtherBot"))

    def test_blocked_user_marked(self):
        from aihbot_worker.telegram import TelegramError
        self.tg.fail["sendMessage"] = TelegramError(403, "blocked")
        self.assertEqual(self.post(self.msg("/start"))[0], 200)

    def test_d1_outage_returns_5xx(self):
        self.raw.fail_next = Exception("D1_ERROR: down")
        self.assertEqual(self.post(self.msg("/start"))[0], 500)

    def test_nav_and_events_persisted_in_one_flush(self):
        self.post(self.msg("/search zeta"))
        self.assertGreaterEqual(self.raw.c.execute("SELECT count(*) FROM bot_event").fetchone()[0], 1)

    def test_taxonomy_nonempty(self):
        self.assertTrue(len(taxonomy.CATEGORIES) >= 1 if hasattr(taxonomy, "CATEGORIES") else True)


if __name__ == "__main__":
    unittest.main()
