import unittest
from helpers import *
from aihbot.users import UserService, valid_user_id


class Users(unittest.TestCase):
    def setUp(self): self.conn = open_db(); self.u = UserService(self.conn)

    def test_minimal_profile_and_timestamps(self):
        row, new = self.u.touch(42); self.assertTrue(new)
        self.assertEqual(set(row.keys()), {"user_id", "first_seen_at", "last_seen_at", "status", "onboarded"})
        row2, new2 = self.u.touch(42); self.assertFalse(new2); self.assertEqual(row2["first_seen_at"], row["first_seen_at"])

    def test_invalid_ids(self):
        for bad in (0, -1, True, None, "5", 2 ** 60, 1.5):
            self.assertFalse(valid_user_id(bad)); 
            with self.assertRaises(ValueError): self.u.touch(bad)

    def test_preferences_persist_and_validate(self):
        self.u.touch(1); self.u.toggle_category(1, "writing"); self.u.toggle_category(1, "design"); self.u.set_pricing(1, "free")
        u2 = UserService(self.conn)
        self.assertEqual(u2.categories(1), ["design", "writing"]); self.assertEqual(u2.pricing(1), "free")
        self.u.toggle_category(1, "design"); self.assertEqual(u2.categories(1), ["writing"])
        with self.assertRaises(ValueError): self.u.toggle_category(1, "evil")
        with self.assertRaises(ValueError): self.u.set_pricing(1, "gold")
        with self.assertRaises(ValueError): self.u.toggle_category(99, "writing")
        self.assertEqual(self.u.pricing(2), "any")

    def test_delete_removes_everything(self):
        self.u.touch(5); self.u.toggle_category(5, "writing"); self.u.set_pricing(5, "oss"); self.u.delete(5)
        for t in ("bot_user", "bot_pref_category", "bot_pref"): self.assertEqual(self.conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0], 0)

    def test_no_message_content_table(self):
        tables = {r[0] for r in self.conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertFalse({"bot_message", "bot_search_log"} & tables)

    def test_account_flow_through_bot(self):
        d, c, conn, _ = make()
        d.handle_update(msg(9, "/account")); self.assertIn("Telegram ID: 9", c.sent[-1][1]); self.assertIn("Free Explorer", c.sent[-1][1])
        d.handle_update(cbq(9, "a:tc:writing")); d.handle_update(cbq(9, "a:sp:freemium"))
        d.handle_update(msg(9, "/account")); self.assertIn("Writing", c.sent[-1][1]); self.assertIn("freemium", c.sent[-1][1])
        d.handle_update(cbq(9, "d:recommended:1")); self.assertIn("Fixture", c.edited[-1][2])
        d.handle_update(cbq(9, "a:del")); self.assertIn("cannot be undone", c.edited[-1][2])
        self.assertEqual(conn.execute("SELECT count(*) FROM bot_user").fetchone()[0], 1)
        d.handle_update(cbq(9, "a:delok")); self.assertIn("deleted", c.edited[-1][2])
        self.assertEqual(conn.execute("SELECT count(*) FROM bot_user").fetchone()[0], 0)
