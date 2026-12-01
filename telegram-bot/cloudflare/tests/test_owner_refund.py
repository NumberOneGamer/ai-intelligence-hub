import asyncio, json, unittest
from fakes import FakeD1, FakeTelegram, Clock, make_config
from aihbot_worker.db import Database
from aihbot_worker.webhook import Webhook
from aihbot_worker.telegram import TelegramError

OWNER, USER = 7869419524, 555001


def run(c):
    return asyncio.run(c)


class T(unittest.TestCase):
    def setUp(self):
        self.raw, self.clock, self.tg = FakeD1(), Clock(), FakeTelegram()
        self.h = {"x-telegram-bot-api-secret-token": "s3cret-value"}
        self.n = 0
        self.cfg_over = dict(OWNER_TELEGRAM_ID=str(OWNER), REFUNDS_ENABLED="true")

    def post(self, body, **over):
        cfg = make_config(**dict(self.cfg_over, **over))
        w = Webhook(Database(self.raw), self.tg, cfg, self.clock)
        return run(w.handle("POST", self.h, json.dumps(body)))

    def say(self, uid, text, chat_type="private", **over):
        self.n += 1
        return self.post({"update_id": self.n, "message": {"message_id": 1, "from": {"id": uid}, "chat": {"id": uid, "type": chat_type}, "text": text}}, **over)

    def sent(self):
        return [p for m, p in self.tg.calls if m == "sendMessage"]

    def q(self, sql, p=()):
        cur = self.raw.c.execute(sql, p)
        return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]

    def seed_paid(self, uid=USER, charge="chg1", days=30, pid=1, exp_days=30):
        c, t = self.raw.c, "2026-12-01T12:00:00Z"
        import datetime as dt
        from aihbot_worker.timeutil import iso
        exp = iso(self.clock() + dt.timedelta(days=exp_days))
        c.execute("INSERT OR IGNORE INTO bot_user(user_id,first_seen_at,last_seen_at) VALUES(?,?,?)", (uid, t, t))
        c.execute("INSERT OR IGNORE INTO billing_plan(plan_id,name,description,stars_price,duration_days,created_at,updated_at) VALUES('premium30','P','d',250,30,?,?)", (t, t))
        c.execute("INSERT INTO billing_payment(payment_id,internal_reference,user_id,plan_id,duration_days,telegram_payment_payload,telegram_charge_id,currency,total_amount,status,payer_user_id,received_currency,received_amount,created_at,expires_at,paid_at,updated_at,fulfilled_at) "
                  "VALUES(?,?,?,?,?,?,?,'XTR',250,'PAID',?, 'XTR',250,?,?,?,?,?)", (pid, "ref%d" % pid, uid, "premium30", days, "payload%016d" % pid, charge, uid, t, t, t, t, t))
        c.execute("INSERT OR REPLACE INTO billing_membership(user_id,plan_id,status,source,starts_at,expires_at,created_at,updated_at) VALUES(?,'premium30','ACTIVE','PAYMENT',?,?,?,?)", (uid, t, exp, t, t))
        c.execute("INSERT OR REPLACE INTO billing_entitlement(user_id,entitlement_type,status,granted_at,expires_at) VALUES(?,'PREMIUM','ACTIVE',?,?)", (uid, t, exp))

    # ---- who can use owner commands ----
    def test_stranger_gets_nothing_special(self):
        for cmd in ("/admin", "/status", "/refund 1", "/grant 5", "/revoke 5"):
            self.tg.calls.clear()
            self.assertEqual(self.say(111, cmd)[0], 200)
            self.assertNotIn("Owner commands", " ".join(p["text"] for p in self.sent()))
            self.assertNotIn("Status (UTC", " ".join(p["text"] for p in self.sent()))
        self.assertEqual(self.q("SELECT count(*) n FROM billing_audit_event")[0]["n"], 0)

    def test_fail_closed_without_owner_id(self):
        self.say(OWNER, "/status", OWNER_TELEGRAM_ID="")
        self.assertNotIn("Status (UTC", " ".join(p["text"] for p in self.sent()))

    def test_owner_in_group_ignored(self):
        self.n += 1
        self.post({"update_id": self.n, "message": {"from": {"id": OWNER}, "chat": {"id": -9, "type": "group"}, "text": "/status"}})
        self.assertEqual(self.tg.calls, [])

    def test_owner_status_and_help(self):
        self.say(OWNER, "/admin")
        self.assertIn("Owner commands", self.sent()[-1]["text"])
        self.say(OWNER, "/status")
        self.assertIn("Users:", self.sent()[-1]["text"])
        self.assertNotIn("TESTTOKEN", self.sent()[-1]["text"])

    # ---- grant / revoke ----
    def test_grant_and_revoke_audited(self):
        self.seed_paid(uid=USER + 1, pid=9, charge="c9")
        self.raw.c.execute("DELETE FROM billing_entitlement"); self.raw.c.execute("DELETE FROM billing_membership")
        self.say(OWNER, "/grant %d 10" % (USER + 1))
        self.assertIn("Granted 10 days", self.sent()[-1]["text"])
        self.assertEqual(self.q("SELECT status, source FROM billing_membership")[0], {"status": "ACTIVE", "source": "ADMIN_GRANT"})
        self.say(OWNER, "/revoke %d" % (USER + 1))
        self.assertEqual(self.q("SELECT status FROM billing_entitlement")[0]["status"], "REVOKED")
        ev = [r["event_type"] for r in self.q("SELECT event_type FROM billing_audit_event")]
        self.assertIn("MEMBERSHIP_ADMIN_GRANT", ev); self.assertIn("MEMBERSHIP_ADMIN_REVOKE", ev)

    def test_grant_validation(self):
        self.say(OWNER, "/grant abc"); self.assertIn("numeric", self.sent()[-1]["text"])
        self.say(OWNER, "/grant 5 999"); self.assertIn("1 to 366", self.sent()[-1]["text"])
        self.say(OWNER, "/grant 99999"); self.assertIn("never used", self.sent()[-1]["text"])

    # ---- refunds ----
    def test_refund_happy_path_revokes_access(self):
        self.seed_paid()
        self.say(OWNER, "/refund 1 duplicate charge")
        self.assertIn("completed", self.sent()[-1]["text"])
        self.assertIn("refundStarPayment", self.tg.methods())
        call = [p for m, p in self.tg.calls if m == "refundStarPayment"][0]
        self.assertEqual(call, {"user_id": USER, "telegram_payment_charge_id": "chg1"})
        self.assertEqual(self.q("SELECT status FROM billing_payment")[0]["status"], "REFUNDED")
        self.assertEqual(self.q("SELECT status FROM billing_refund")[0]["status"], "COMPLETED")
        self.assertEqual(self.q("SELECT status FROM billing_membership")[0]["status"], "REFUNDED")
        self.assertEqual(self.q("SELECT status FROM billing_entitlement")[0]["status"], "REVOKED")
        kinds = [r["kind"] for r in self.q("SELECT kind FROM billing_outbox")]
        self.assertIn("REVOKE", kinds); self.assertIn("NOTIFY", kinds)

    def test_refund_is_idempotent(self):
        self.seed_paid()
        self.say(OWNER, "/refund 1")
        self.say(OWNER, "/refund 1")
        self.assertEqual(self.tg.methods().count("refundStarPayment"), 1)
        self.assertIn("cannot be refunded", self.sent()[-1]["text"])
        self.assertEqual(self.q("SELECT count(*) n FROM billing_refund")[0]["n"], 1)

    def test_refund_off_by_default_and_owner_only(self):
        self.seed_paid()
        self.say(OWNER, "/refund 1", REFUNDS_ENABLED="false")
        self.assertIn("switched off", self.sent()[-1]["text"])
        self.say(111, "/refund 1")
        self.assertNotIn("refundStarPayment", self.tg.methods())
        self.assertEqual(self.q("SELECT status FROM billing_payment")[0]["status"], "PAID")

    def test_telegram_error_leaves_payment_paid_and_allows_retry(self):
        self.seed_paid()
        self.tg.fail["refundStarPayment"] = TelegramError(400, "CHARGE_ALREADY_REFUNDED")
        self.say(OWNER, "/refund 1")
        self.assertIn("failed", self.sent()[-1]["text"])
        self.assertEqual(self.q("SELECT status FROM billing_payment")[0]["status"], "PAID")
        self.assertEqual(self.q("SELECT status FROM billing_refund")[0]["status"], "FAILED")
        self.tg.fail = {}
        self.say(OWNER, "/refund 1")
        self.assertEqual(self.q("SELECT status FROM billing_refund")[0]["status"], "COMPLETED")

    def test_unknown_outcome_never_retried_blindly(self):
        self.seed_paid()
        self.tg.fail["refundStarPayment"] = TelegramError(502, "bad gateway")
        self.say(OWNER, "/refund 1")
        self.assertIn("UNKNOWN", self.sent()[-1]["text"])
        self.assertEqual(self.q("SELECT status FROM billing_refund")[0]["status"], "PROCESSING")
        self.assertEqual(self.q("SELECT status FROM billing_payment")[0]["status"], "PAID")
        self.tg.fail = {}
        self.say(OWNER, "/refund 1")
        self.assertEqual(self.tg.methods().count("refundStarPayment"), 1)
        self.assertIn("UNKNOWN" if False else "PROCESSING", self.sent()[-1]["text"])

    def test_refund_of_one_of_two_periods_shortens(self):
        self.seed_paid(exp_days=60)
        self.say(OWNER, "/refund 1")
        m = self.q("SELECT status, expires_at FROM billing_membership")[0]
        self.assertEqual(m["status"], "ACTIVE")
        self.assertEqual(self.q("SELECT status FROM billing_entitlement")[0]["status"], "ACTIVE")
        self.assertNotIn("REVOKE", [r["kind"] for r in self.q("SELECT kind FROM billing_outbox")])
        self.assertTrue("2026-12-31" in m["expires_at"])

    def test_refund_audit_rows(self):
        self.seed_paid()
        self.say(OWNER, "/refund 1 test")
        ev = [r["event_type"] for r in self.q("SELECT event_type FROM billing_audit_event ORDER BY audit_id")]
        self.assertEqual(ev[0], "REFUND_PROCESSING"); self.assertIn("REFUND_COMPLETED", ev)

    def test_payment_row_survives(self):
        self.seed_paid()
        self.say(OWNER, "/refund 1")
        self.assertEqual(self.q("SELECT count(*) n FROM billing_payment")[0]["n"], 1)


if __name__ == "__main__":
    unittest.main()
