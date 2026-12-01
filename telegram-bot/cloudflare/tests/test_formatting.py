import asyncio, json, re, unittest
from fakes import FakeD1, FakeTelegram, Clock, make_config
from aihbot_worker.db import Database
from aihbot_worker.webhook import Webhook
from aihbot_worker.ui import Reply
from aihbot_worker import fmt
from aihbot_worker.policies import help_text

OWNER = 7869419524
HOSTILE = 'Evil & <script>alert(1)</script> "quoted"'


def plain(html):
    return re.sub(r"<[^>]+>", "", html)


class T(unittest.TestCase):
    def setUp(self):
        self.raw, self.clock, self.tg = FakeD1(), Clock(), FakeTelegram()
        self.h = {"x-telegram-bot-api-secret-token": "s3cret-value"}
        self.n = 0

    def cfg(self, **o):
        return make_config(**dict(dict(OWNER_TELEGRAM_ID=str(OWNER)), **o))

    def say(self, text, uid=OWNER):
        self.n += 1
        w = Webhook(Database(self.raw), self.tg, self.cfg(), self.clock)
        return asyncio.run(w.handle("POST", self.h, json.dumps({"update_id": self.n, "message": {"message_id": 1, "from": {"id": uid}, "chat": {"id": uid, "type": "private"}, "text": text}})))

    def sent(self):
        return [p for m, p in self.tg.calls if m == "sendMessage"][-1]["text"]

    def test_validate_accepts_our_tags_and_rejects_raw_markup(self):
        self.assertTrue(fmt.validate(help_text()))
        self.assertTrue(fmt.validate("<b>x</b> <blockquote>y</blockquote>"))
        self.assertFalse(fmt.validate("<script>x</script>"))
        self.assertFalse(fmt.validate("<b>unclosed"))
        self.assertFalse(fmt.validate("Tom & Jerry"))
        self.assertTrue(fmt.validate("Tom &amp; Jerry"))

    def test_screen_escapes_and_lays_out_without_changing_words(self):
        out = fmt.screen("Discover tools\n\nA & B < C\n\nPricing:\n- one\n- two")
        self.assertTrue(fmt.validate(out))
        self.assertIn("<b>Discover tools</b>", out)
        self.assertIn("A &amp; B &lt; C", out)
        self.assertIn("<b>Pricing:</b>", out)
        self.assertIn("• one", out)
        import html as _h
        back = _h.unescape(plain(out)).replace("• ", "- ").replace("🧭 ", "").strip()
        self.assertEqual(back, "Discover tools\n\nA & B < C\n\nPricing:\n- one\n- two")

    def test_reply_screens_plain_text_but_leaves_html_alone(self):
        self.assertIn("<b>", Reply("Hello there").text)
        self.assertEqual(Reply(help_text(), html=True).text, help_text())

    def test_truncate_never_leaves_an_open_tag(self):
        long = "<b>" + ("x" * 5000) + "</b>"
        out = fmt.truncate(long, 3900)
        self.assertLessEqual(len(out), 3900)
        self.assertTrue(fmt.validate(out))

    def test_tool_screen_with_hostile_name_stays_valid(self):
        self.raw.c.execute("INSERT INTO tool(tool_id,name,slug,official_website_url,primary_category,verification_status,editorial_status,record_json) VALUES('t1',?,'evil','https://e.com/?a=1&b=2','writing','VERIFIED','APPROVED','{\"pricing_model\":\"FREEMIUM\"}')", (HOSTILE,))
        self.raw.c.execute("INSERT INTO claim(claim_id,tool_id,field_path,statement,state,verified_at) VALUES('c1','t1','description',?,'VERIFIED','2026-12-01T00:00:00Z')", (HOSTILE,))
        self.raw.c.execute("INSERT INTO claim(claim_id,tool_id,field_path,statement,state,verified_at) VALUES('c2','t1','free_plan_available',?,'VERIFIED','2026-12-01T00:00:00Z')", (HOSTILE,))
        self.say("/dryrun evil public")
        t = self.sent()
        self.assertTrue(fmt.validate(t), t)
        self.assertNotIn("<script>", t)
        self.assertIn("&lt;script&gt;", t)
        # the facts are unchanged, only escaped
        self.assertIn(HOSTILE.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"), t)

    def test_owner_help_and_claims_are_valid_html(self):
        self.raw.c.execute("INSERT INTO tool(tool_id,name,slug,official_website_url,primary_category,verification_status,editorial_status,record_json) VALUES('t1',?,'evil','https://e.com','writing','UNVERIFIED','RESEARCHING','{}')", (HOSTILE,))
        self.raw.c.execute("INSERT INTO claim(claim_id,tool_id,field_path,statement,state) VALUES('c1','t1','description',?,'PROPOSED')", (HOSTILE,))
        self.say("/admin"); self.assertTrue(fmt.validate(self.sent()))
        self.say("/pending"); self.assertTrue(fmt.validate(self.sent()))
        self.say("/claims evil"); t = self.sent()
        self.assertTrue(fmt.validate(t), t)
        self.assertNotIn("<script>", t)

    def test_help_screen_is_valid_and_keeps_its_commands(self):
        self.say("/help")
        t = self.sent()
        self.assertTrue(fmt.validate(t))
        for cmd in ("/search", "/categories", "/workflows", "/free", "/premium", "/membership", "/account", "/support", "/paysupport", "/terms", "/start"):
            self.assertIn(cmd, t)


if __name__ == "__main__":
    unittest.main()
