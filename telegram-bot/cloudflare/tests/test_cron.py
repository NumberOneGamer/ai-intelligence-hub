import asyncio, unittest
from fakes import FakeD1, FakeTelegram, Clock, make_config
from aihbot_worker.db import Database
from aihbot_worker.billing import Billing
from aihbot_worker.cron import maintain
from aihbot_worker.outbox import Outbox, MAX_ATTEMPTS
from aihbot_worker.telegram import TelegramError


def run(c):
    return asyncio.run(c)


class T(unittest.TestCase):
    def setUp(self):
        self.raw, self.clock, self.tg = FakeD1(), Clock(), FakeTelegram()
        self.cfg = make_config()
        self.db = Database(self.raw)

    def q(self, sql, p=()):
        cur = self.raw.c.execute(sql, p)
        return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]

    async def pay(self, uid=42, charge="c1"):
        b = Billing(self.db, self.cfg, self.clock)
        p, _ = await b.start_checkout(uid)
        await b.pre_checkout({"id": "q", "from": {"id": uid}, "invoice_payload": p["telegram_payment_payload"], "currency": "XTR", "total_amount": 250})
        return await b.process_successful_payment(uid, {"telegram_payment_charge_id": charge, "invoice_payload": p["telegram_payment_payload"], "currency": "XTR", "total_amount": 250})

    def test_outbox_delivers_notify_and_provision_once(self):
        run(self.pay())
        s = run(Outbox(self.db, self.tg, self.cfg, self.clock).run())
        self.assertEqual((s["claimed"], s["done"]), (2, 2))
        self.assertEqual(sorted(self.tg.methods()), ["createChatInviteLink", "sendMessage", "sendMessage"])
        s = run(Outbox(self.db, self.tg, self.cfg, self.clock).run())
        self.assertEqual(s["claimed"], 0)
        self.assertEqual(self.q("select status from billing_access_provisioning")[0]["status"], "LINK_ISSUED")
        self.assertTrue(all("invite_link" not in str(p) for m, p in self.tg.calls if m == "answerPreCheckoutQuery"))

    def test_lease_prevents_double_claim_and_retry_backoff_then_failed(self):
        run(self.pay())
        self.tg.fail["sendMessage"] = TelegramError(500, "x")
        ob = Outbox(self.db, self.tg, self.cfg, self.clock)
        s = run(ob.run())
        self.assertEqual(s["retry"], 2)   # NOTIFY and the PROVISION message both fail
        self.assertEqual(run(ob.run())["claimed"], 0)                      # leased / backed off
        for _ in range(MAX_ATTEMPTS + 2):
            self.clock.advance(hours=2)
            run(ob.run())
        n = self.q("select status, attempts from billing_outbox where kind='NOTIFY'")[0]
        self.assertEqual((n["status"], n["attempts"]), ("FAILED", MAX_ATTEMPTS))
        self.assertEqual(len(self.q("select * from billing_audit_event where event_type='OUTBOX_FAILED'")), 2)

    def test_blocked_user_notify_is_done_not_retried(self):
        run(self.pay())
        self.tg.fail["sendMessage"] = TelegramError(403, "blocked")
        run(Outbox(self.db, self.tg, self.cfg, self.clock).run())
        self.assertEqual(self.q("select status from billing_outbox where kind='NOTIFY'")[0]["status"], "DONE")

    def test_expiry_revokes_member(self):
        run(self.pay())
        ob = Outbox(self.db, self.tg, self.cfg, self.clock)
        run(ob.run())
        self.clock.advance(days=31)
        s = run(maintain(self.db, self.tg, self.cfg, self.clock))
        self.assertEqual(s["memberships_expired"], 1)
        self.assertIn("banChatMember", self.tg.methods())
        self.assertIn("unbanChatMember", self.tg.methods())
        self.assertEqual(self.q("select status from billing_access_provisioning")[0]["status"], "REMOVED")

    def test_renewed_member_not_revoked(self):
        run(self.pay())
        self.clock.advance(days=29)
        run(self.pay(charge="c2"))
        self.clock.advance(days=2)           # past the first period, inside the second
        self.q("select 1")
        run(maintain(self.db, self.tg, self.cfg, self.clock))
        self.assertNotIn("banChatMember", self.tg.methods())

    def test_maintain_records_job_run_and_usage_and_prunes(self):
        s = run(maintain(self.db, self.tg, self.cfg, self.clock))
        self.assertTrue(s["plan_synced"])
        r = self.q("select * from job_run")[0]
        self.assertEqual((r["job"], r["ok"]), ("maintain", 1))
        self.raw.c.execute("insert into processed_update values(1,'DONE','2026-11-01T00:00:00Z','2026-11-01T00:00:00Z')")
        run(maintain(self.db, self.tg, self.cfg, self.clock))
        self.assertEqual(self.q("select count(*) n from processed_update")[0]["n"], 0)

    def test_maintain_failure_is_visible(self):
        self.raw.fail_next = Exception("D1_ERROR: Network connection lost")
        with self.assertRaises(Exception):
            run(maintain(self.db, self.tg, self.cfg, self.clock))
        self.assertEqual(self.q("select ok from job_run")[0]["ok"], 0)

    def test_maintain_without_billing_config_is_safe(self):
        s = run(maintain(self.db, self.tg, make_config(PREMIUM_STARS_PRICE=""), self.clock))
        self.assertFalse(s["plan_synced"])


if __name__ == "__main__":
    unittest.main()
