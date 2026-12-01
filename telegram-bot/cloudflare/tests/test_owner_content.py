import asyncio, json, unittest
from fakes import FakeD1, FakeTelegram, Clock, make_config
from aihbot_worker.db import Database
from aihbot_worker.webhook import Webhook
from aihbot_worker.content import ContentService
from aihbot_worker.access import AccessPolicy

OWNER = 7869419524


def run(c):
    return asyncio.run(c)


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
        return run(w.handle("POST", self.h, json.dumps({"update_id": self.n, "message": {"message_id": 1, "from": {"id": uid}, "chat": {"id": uid, "type": "private"}, "text": text}})))

    def last(self):
        return [p for m, p in self.tg.calls if m == "sendMessage"][-1]["text"]

    def q(self, sql, p=()):
        cur = self.raw.c.execute(sql, p)
        return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]

    def seed(self, slug="zeta", desc_state="PROPOSED", price_state="PROPOSED", model="FREEMIUM"):
        self.raw.c.execute("INSERT INTO tool(tool_id,name,slug,official_website_url,primary_category,verification_status,editorial_status,record_json) VALUES(?,?,?,?,?,?,?,?)",
                           ("t-" + slug, slug.title(), slug, "https://example.com", "writing", "UNVERIFIED", "RESEARCHING", json.dumps({"pricing_model": model})))
        self.raw.c.execute("INSERT INTO claim(claim_id,tool_id,field_path,statement,state) VALUES(?,?,?,?,?)",
                           ("d" + slug, "t-" + slug, "description", "A writing helper.", desc_state))
        self.raw.c.execute("INSERT INTO claim(claim_id,tool_id,field_path,statement,state) VALUES(?,?,?,?,?)",
                           ("p" + slug, "t-" + slug, "free_plan_available", "Has a free plan.", price_state))

    def cards(self):
        return run(ContentService(Database(self.raw), AccessPolicy(Database(self.raw), self.clock)).eligible_cards())

    def test_pending_lists_tools_and_their_gaps(self):
        self.seed()
        self.say("/pending")
        t = self.last()
        self.assertIn("zeta", t); self.assertIn("RESEARCHING", t); self.assertIn("description no", t); self.assertIn("pricing no", t)

    def test_claims_shows_statements_for_owner(self):
        self.seed()
        self.say("/claims zeta")
        self.assertIn("A writing helper.", self.last())
        self.assertIn("https://example.com", self.last())

    def test_stranger_cannot_verify_or_approve(self):
        self.seed()
        self.say("/verify zeta", uid=111)
        self.say("/approve_tool zeta", uid=111)
        self.assertEqual(self.q("SELECT state FROM claim WHERE claim_id='dzeta'")[0]["state"], "PROPOSED")
        self.assertEqual(self.q("SELECT editorial_status FROM tool")[0]["editorial_status"], "RESEARCHING")

    def test_verify_marks_claims_and_records_the_owner(self):
        self.seed()
        self.say("/verify zeta")
        self.assertIn("2 claims marked VERIFIED", self.last())
        rows = self.q("SELECT state, verified_at, verified_by FROM claim ORDER BY claim_id")
        self.assertTrue(all(r["state"] == "VERIFIED" and r["verified_at"] and r["verified_by"] == str(OWNER) for r in rows))
        self.assertEqual(self.q("SELECT verification_status FROM tool")[0]["verification_status"], "VERIFIED")
        self.assertTrue(self.q("SELECT * FROM billing_audit_event WHERE event_type='TOOL_VERIFIED'"))

    def test_nothing_is_visible_before_approval(self):
        self.seed()
        self.assertEqual(self.cards(), [])
        self.say("/verify zeta")
        self.assertEqual(self.cards(), [])
        self.say("/approve_tool zeta")
        self.assertIn("APPROVED", self.last())
        self.assertIn("did not post it", self.last())          # approval and posting are separate steps
        self.assertIn("/post zeta public|premium", self.last())
        self.assertIn("Sending is currently OFF", self.last())
        self.assertEqual([c.slug for c in self.cards()], ["zeta"])

    def test_approve_refuses_unverified_tool(self):
        self.seed()
        self.say("/approve_tool zeta")
        self.assertIn("not verified yet", self.last())
        self.assertEqual(self.q("SELECT editorial_status FROM tool")[0]["editorial_status"], "RESEARCHING")

    def test_approve_refuses_missing_verified_pricing(self):
        self.seed()
        self.raw.c.execute("UPDATE claim SET state='VERIFIED', verified_at='2026-12-01T00:00:00Z', verified_by=? WHERE claim_id='dzeta'", (str(OWNER),))
        self.raw.c.execute("UPDATE tool SET verification_status='VERIFIED'")
        self.say("/approve_tool zeta")
        self.assertIn("pricing", self.last())
        self.assertEqual(self.cards(), [])

    def test_hide_tool_removes_it_from_the_library(self):
        self.seed(desc_state="VERIFIED", price_state="VERIFIED")
        self.raw.c.execute("UPDATE tool SET verification_status='VERIFIED', editorial_status='APPROVED'")
        self.assertEqual(len(self.cards()), 1)
        self.say("/hide_tool zeta")
        self.assertIn("hidden", self.last())
        self.assertEqual(self.cards(), [])

    def test_unknown_slug_is_refused(self):
        self.say("/verify nosuch")
        self.assertIn("No tool with slug", self.last())


if __name__ == "__main__":
    unittest.main()
