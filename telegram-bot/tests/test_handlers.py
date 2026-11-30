import unittest
from helpers import *
from aihbot.handlers import COMMANDS, bot_commands, RateLimiter
from aihbot.telegram import TelegramError


def texts(c): return [t for _, t, _ in c.sent]


class Commands(unittest.TestCase):
    def setUp(self): self.d, self.c, self.conn, self.ids = make()

    def test_every_registered_command_responds(self):
        for cmd in COMMANDS:
            self.c.sent.clear(); self.d.handle_update(msg(7, "/" + cmd))
            self.assertEqual(len(self.c.sent), 1, cmd); self.assertTrue(self.c.sent[0][1])

    def test_registered_commands_match_brief(self):
        self.assertEqual([c for c, _ in bot_commands()], ["start", "help", "search", "categories", "workflows", "free", "premium", "membership", "account", "support", "terms", "paysupport"])

    def test_start_onboarding_creates_user_and_event(self):
        self.d.handle_update(msg(7, "/start"))
        self.assertIn("Curated AI tools. Practical workflows. Real productivity.", texts(self.c)[0])
        self.assertIn("Free:", texts(self.c)[0]); self.assertIn("Premium:", texts(self.c)[0])
        self.assertEqual(self.conn.execute("SELECT count(*) FROM bot_user").fetchone()[0], 1)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM bot_event WHERE name='bot_started'").fetchone()[0], 1)
        self.d.handle_update(msg(7, "/start"))
        self.assertEqual(self.conn.execute("SELECT count(*) FROM bot_event WHERE name='bot_started'").fetchone()[0], 1)
        self.d.handle_update(cbq(7, "h")); self.d.handle_update(cbq(7, "h"))
        self.assertEqual(self.conn.execute("SELECT count(*) FROM bot_event WHERE name='onboarding_completed'").fetchone()[0], 1)

    def test_search_command_and_plain_text(self):
        self.d.handle_update(msg(7, "/search fixture writer")); self.assertIn("Fixture Writer", texts(self.c)[-1])
        self.d.handle_update(msg(7, "image generators")); self.assertIn("Fixture Painter", texts(self.c)[-1])
        self.d.handle_update(msg(7, "/search")); self.assertIn("What are you looking for", texts(self.c)[-1])
        self.d.handle_update(msg(7, "/search qqqqzzzz")); self.assertIn("No tools matched", texts(self.c)[-1])

    def test_unknown_command_and_other_bot_target(self):
        self.d.handle_update(msg(7, "/admin")); self.assertIn("not available", texts(self.c)[-1])
        self.d.handle_update(msg(7, "/pay")); self.assertIn("not available", texts(self.c)[-1])
        n = len(self.c.sent); self.d.bot_username = "mybot"
        self.d.handle_update(msg(7, "/help@otherbot")); self.assertEqual(len(self.c.sent), n)
        self.d.handle_update(msg(7, "/help@MyBot")); self.assertEqual(len(self.c.sent), n + 1)

    def test_non_private_chats_non_text_and_bots_ignored(self):
        self.d.handle_update(msg(7, "/start", chat_type="group", cid=-100)); self.assertEqual(self.c.sent, [])
        m = msg(7, "/start"); m["message"]["from"]["is_bot"] = True; self.d.handle_update(m); self.assertEqual(self.c.sent, [])
        m = msg(7, "x"); del m["message"]["text"]; self.d.handle_update(m); self.assertIn("text messages only", texts(self.c)[-1])
        for junk in (None, [], "str", {"weird": 1}, {"message": None}, {"message": {"from": {"id": "x"}}}, {"callback_query": {}}, {"callback_query": {"id": 1}}):
            self.d.handle_update(junk)

    def test_oversized_input(self):
        self.d.handle_update(msg(7, "a" * 5000)); self.assertIn("too long", texts(self.c)[-1])
        self.assertEqual(self.conn.execute("SELECT count(*) FROM bot_user").fetchone()[0], 0)


class Navigation(unittest.TestCase):
    def setUp(self): self.d, self.c, self.conn, self.ids = make()

    def click(self, data, uid=7):
        self.c.edited.clear(); self.d.handle_update(cbq(uid, data)); return self.c.edited[-1][2], self.c.edited[-1][3]

    def test_tool_flow_with_back(self):
        t, m = self.click("c:writing:all:1"); self.assertIn("Fixture Writer", t)
        t, m = self.click("t:fixture-writer")
        self.assertIn("Last verified:", t); self.assertIn("checked by a person", t); self.assertIn("Editorial rating: 4.0/5", t)
        back = [b for b in all_buttons(m) if b["text"] == "Back"][0]["callback_data"]
        self.assertEqual(back, "c:writing:all:1")
        urls = [b["url"] for b in all_buttons(m) if "url" in b]; self.assertEqual(urls, ["https://fixture-writer.example.com/"])
        self.assertNotIn("TL-0", t); self.assertNotIn("CLM-", t); self.assertNotIn("SRC-", t)

    def test_unavailable_tool_and_expired_search(self):
        t, _ = self.click("t:no-such-tool"); self.assertIn("not available", t)
        t, _ = self.click("s:2"); self.assertIn("expired", t)
        t, _ = self.click("t:fixture-proposed"); self.assertIn("not available", t)

    def test_search_pagination_uses_stored_query(self):
        self.d.screens.content.page_size = 2; self.d.screens.search_svc.page_size = 2
        self.d.handle_update(msg(7, "fixture")); t, m = self.click("s:2"); self.assertIn("Results", t)
        self.assertNotIn("Fixture Proposed", t)

    def test_invalid_and_forged_callbacks(self):
        for bad in ("garbage", "m:admin", "t:../../x", "a:delok:extra", "d:free:9999", "w:'; DROP"):
            t, m = self.click(bad); self.assertIn("no longer valid", t, bad)
        self.assertEqual(self.conn.execute("SELECT count(*) FROM tool").fetchone()[0], 7)

    def test_callback_from_another_chat_is_not_processed(self):
        q = cbq(7, "m:acct"); q["callback_query"]["message"]["chat"]["id"] = 999
        self.c.edited.clear(); self.d.handle_update(q); self.assertEqual(self.c.edited, []); self.assertEqual(len(self.c.answered), 1)

    def test_repeated_interactions_are_safe(self):
        for _ in range(5): t, _ = self.click("m:discover")
        self.assertIn("Discover tools", t)
        for _ in range(3): self.click("a:tc:writing")
        self.assertEqual(self.conn.execute("SELECT count(*) FROM bot_pref_category").fetchone()[0], 1)

    def test_edit_not_modified_is_ignored_and_old_message_resent(self):
        self.c.fail["edit"] = TelegramError("Bad Request: message is not modified", 400)
        self.d.handle_update(cbq(7, "m:discover")); self.assertEqual(self.c.sent, [])
        self.c.fail["edit"] = TelegramError("Bad Request: message to edit not found", 400)
        self.d.handle_update(cbq(7, "m:discover")); self.assertEqual(len(self.c.sent), 1)

    def test_premium_forged_callback_cannot_unlock_steps(self):
        t, m = self.click("w:fixture-premium-flow")
        self.assertNotIn("PREMIUM-SECRET-STEP", t); self.assertIn("premium workflow with 3 steps", t); self.assertIn("NOT executed", t) if False else None
        for slug in ("fixture-premium-flow",):
            self.c.sent.clear(); self.d.handle_update(msg(7, "/workflows"))
            self.assertNotIn("PREMIUM-SECRET-STEP", texts(self.c)[-1])
        t, _ = self.click("w:fixture-public-flow"); self.assertIn("Steps:", t); self.assertIn("public step", t); self.assertIn("NOT executed", t)

    def test_workflow_labels_tested_vs_documented(self):
        t, _ = self.click("w:fixture-premium-flow"); self.assertIn("Tested by AIH editors", t)
        t, _ = self.click("w:fixture-public-flow"); self.assertIn("Documented but NOT executed", t); self.assertIn("estimate, not measured", t)

    def test_hidden_workflows_not_reachable(self):
        for s in ("fixture-hidden-flow", "fixture-draft-flow"):
            t, _ = self.click(f"w:{s}"); self.assertIn("not available", t)

    def test_free_resources_and_premium_preview(self):
        t, _ = self.click("r:all:1"); self.assertIn("Free learning resource", t); self.assertNotIn("premium-only", t); self.assertIn("Source: Fixture source", t)
        t, _ = self.click("m:prem"); self.assertIn("Fixture sample comparison", t); self.assertIn("not available through this bot yet", t)
        t, _ = self.click("pv:PV-1"); self.assertIn("preview only", t)
        t, _ = self.click("m:mem"); self.assertIn("cannot be bought yet", t); self.assertNotIn("$", t)

    def test_support_terms_help_texts(self):
        t, _ = self.click("m:support"); self.assertIn("Billing support: [placeholder", t); self.assertIn("not configured yet", t)
        self.d.screens.support = "support@example.com"; t, _ = self.click("m:support"); self.assertIn("support@example.com", t)
        t, _ = self.click("m:terms"); self.assertIn("not a legal agreement", t)

    def test_analytics_events_have_no_personal_text(self):
        self.d.handle_update(msg(7, "secret query words")); self.click("t:fixture-writer"); self.click("c:writing:all:1"); self.click("w:fixture-public-flow"); self.click("m:prem"); self.click("m:support")
        rows = self.conn.execute("SELECT name, user_hash, props_json FROM bot_event").fetchall()
        names = {r[0] for r in rows}
        self.assertTrue({"search_performed", "tool_viewed", "category_opened", "workflow_viewed", "premium_preview_opened", "support_opened"} <= names)
        blob = " ".join(f"{r[1]} {r[2]}" for r in rows); self.assertNotIn("secret", blob)
        self.assertTrue(all(r[1] != "7" for r in rows))


class EmptyLibrary(unittest.TestCase):
    def test_honest_empty_states_everywhere(self):
        d, c, conn, _ = make(fixture=False)
        def click(data): c.edited.clear(); d.handle_update(cbq(7, data)); return c.edited[-1][2]
        for data in ("m:discover", "d:featured:1", "d:free:1", "m:cats", "c:writing:all:1", "m:wf", "r:all:1", "m:prem"):
            t = click(data); self.assertTrue("being prepared" in t or "No " in t, (data, t))
        d.handle_update(msg(7, "writing tools")); self.assertIn("being prepared", texts(c)[-1])
        self.assertNotIn("Fixture", " ".join(texts(c)))


class Resilience(unittest.TestCase):
    def test_database_error_gives_generic_message(self):
        d, c, conn, _ = make()
        d.screens.content.c = type("Broken", (), {"execute": lambda *a, **k: (_ for _ in ()).throw(__import__("sqlite3").OperationalError("boom"))})()
        d.handle_update(cbq(7, "m:discover")); self.assertIn("Something went wrong", c.edited[-1][2]); self.assertNotIn("boom", c.edited[-1][2])

    def test_unexpected_exception_does_not_crash(self):
        d, c, conn, _ = make()
        d.screens.search = lambda *a, **k: 1 / 0
        d.handle_update(msg(7, "hello there")); self.assertIn("Something went wrong", texts(c)[-1])

    def test_blocked_user_marked_on_403(self):
        d, c, conn, _ = make(); c.fail["send"] = TelegramError("Forbidden: bot was blocked by the user", 403)
        d.handle_update(msg(7, "/help")); self.assertEqual(conn.execute("SELECT status FROM bot_user WHERE user_id=7").fetchone()[0], "BLOCKED")
        c.fail.clear(); d.handle_update(msg(7, "/help")); self.assertEqual(conn.execute("SELECT status FROM bot_user WHERE user_id=7").fetchone()[0], "ACTIVE")

    def test_telegram_errors_are_contained(self):
        d, c, conn, _ = make(); c.fail["answer"] = TelegramError("x", 400); c.fail["send"] = TelegramError("y", 500)
        d.handle_update(msg(7, "/help")); d.handle_update(cbq(7, "h"))

    def test_rate_limit(self):
        t = [0.0]; rl = RateLimiter(3, 10, clock=lambda: t[0])
        d, c, conn, _ = make(limiter=rl)
        for _ in range(6): d.handle_update(msg(7, "/help"))
        self.assertEqual(len(c.sent), 3)
        d.handle_update(cbq(7, "h")); self.assertIn("a bit fast", c.answered[-1][1])
        t[0] = 11; d.handle_update(msg(7, "/help")); self.assertEqual(len(c.sent), 4)
        d.handle_update(msg(8, "/help")); self.assertEqual(len(c.sent), 5)
