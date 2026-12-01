import asyncio, json, unittest
from fakes import FakeD1, FakeTelegram, Clock, make_config
from aihbot_worker.db import Database
from aihbot_worker.webhook import Webhook
from aihbot_worker.telegram import TelegramError

CH = "-100555"


def run(c):
    return asyncio.run(c)


class T(unittest.TestCase):
    def setUp(self):
        self.raw, self.clock, self.tg = FakeD1(), Clock(), FakeTelegram()
        self.tg.members = {}
        self.cfg = make_config(PUBLIC_CHANNEL_ID=CH, PUBLIC_CHANNEL_USERNAME="@pubchan", OWNER_TELEGRAM_ID="99")
        self.w = Webhook(Database(self.raw), self.tg, self.cfg, self.clock)
        self.h = {"x-telegram-bot-api-secret-token": "s3cret-value"}
        self.n = 0

    def post(self, body):
        self.n += 1; body["update_id"] = self.n
        return run(self.w.handle("POST", self.h, json.dumps(body)))

    def say(self, text, uid=7):
        self.tg.calls.clear()
        self.post({"message": {"message_id": 1, "from": {"id": uid}, "chat": {"id": uid, "type": "private"}, "text": text}})
        return [c for c in self.tg.calls if c[0] == "sendMessage"]

    def press(self, data, uid=7):
        self.tg.calls.clear()
        self.post({"callback_query": {"id": "q%d" % self.n, "from": {"id": uid}, "data": data,
                                      "message": {"message_id": 5, "chat": {"id": uid, "type": "private"}}}})
        return self.tg.calls

    def test_non_member_start_gets_join_and_verify(self):
        s = self.say("/start")
        self.assertEqual(len(s), 1)
        t = s[0][1]["text"]; self.assertIn("Join the public channel first", t)
        kb = json.dumps(s[0][1]["reply_markup"])
        self.assertIn("https://t.me/pubchan", kb); self.assertIn('"v"', kb)

    def test_gated_commands_and_search_blocked(self):
        for t in ("/search x", "/categories", "/free", "/premium", "/membership", "free image tool", "/nosuch"):
            self.assertIn("Join the public channel first", self.say(t)[0][1]["text"], t)

    def test_exempt_commands_work_for_non_members(self):
        for t in ("/help", "/terms", "/support", "/paysupport"):
            self.assertNotIn("Join the public channel first", self.say(t)[0][1]["text"], t)

    def test_member_passes_then_leaving_blocks_again(self):
        self.tg.members[7] = "member"
        self.assertNotIn("Join the public channel", self.say("/categories")[0][1]["text"])
        self.tg.members[7] = "left"
        self.assertIn("Join the public channel first", self.say("/categories")[0][1]["text"])
        self.assertIn("Join the public channel first", self.say("/start")[0][1]["text"])

    def test_verify_button_flow(self):
        calls = self.press("v")
        ans = [c for c in calls if c[0] == "answerCallbackQuery"][0][1]["text"]
        self.assertIn("Not a member yet", ans)
        self.assertTrue(any(c[0] == "editMessageText" and "Join the public channel first" in c[1]["text"] for c in calls))
        self.tg.members[7] = "member"
        calls = self.press("v")
        self.assertIn("Verified", [c for c in calls if c[0] == "answerCallbackQuery"][0][1]["text"])
        self.assertTrue(any(c[0] == "editMessageText" and "Join the public channel" not in c[1]["text"] for c in calls))

    def test_other_buttons_blocked_after_leaving(self):
        self.tg.members[7] = "member"
        self.assertTrue(any(c[0] == "editMessageText" and "Join the public channel" not in c[1]["text"] for c in self.press("m:cats")))
        self.tg.members[7] = "kicked"
        calls = self.press("m:cats")
        self.assertTrue(any(c[0] == "editMessageText" and "Join the public channel first" in c[1]["text"] for c in calls))
        self.assertTrue(any(c[0] == "editMessageText" and "Join the public channel" not in c[1]["text"] for c in self.press("m:help")))

    def test_check_error_fails_closed_with_retry(self):
        self.tg.fail["getChatMember"] = TelegramError(400, "chat not found")
        t = self.say("/categories")[0][1]["text"]
        self.assertIn("Could not verify", t)
        calls = self.press("v")
        self.assertIn("Could not verify", [c for c in calls if c[0] == "answerCallbackQuery"][0][1]["text"])
        del self.tg.fail["getChatMember"]; self.tg.members[7] = "administrator"
        self.assertNotIn("Join the public channel", self.say("/categories")[0][1]["text"])

    def test_owner_exempt_and_gate_off_without_config(self):
        self.assertNotIn("Join the public channel", self.say("/categories", uid=99)[0][1]["text"])
        w = Webhook(Database(self.raw), self.tg, make_config(), self.clock)
        self.tg.calls.clear()
        run(w.handle("POST", self.h, json.dumps({"update_id": 500, "message": {"message_id": 1, "from": {"id": 8}, "chat": {"id": 8, "type": "private"}, "text": "/categories"}})))
        self.assertFalse(any(c[0] == "getChatMember" for c in self.tg.calls))

    def test_screens_are_valid_html_with_one_emoji(self):
        from aihbot_worker import fmt
        from aihbot_worker.handlers import _mode
        g = self.w.app.gate
        for st in ("not_member", "unknown"):
            r = g.screen(st)
            self.assertEqual(_mode(r), "HTML"); self.assertTrue(fmt.validate(r.text))
            self.assertTrue(r.text.startswith("<b>\U0001F512")); self.assertNotIn("&lt;", r.text); self.assertNotIn("\u2728", r.text)

    def test_restricted_member_flag(self):
        self.tg.members[7] = "restricted"
        self.assertIn("Join the public channel first", self.say("/free")[0][1]["text"])


if __name__ == "__main__":
    unittest.main()
