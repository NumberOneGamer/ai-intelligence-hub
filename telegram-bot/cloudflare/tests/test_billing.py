import asyncio, json, unittest
from fakes import FakeD1, Clock, make_config
from aihbot_worker.db import Database, D1Error
from aihbot_worker.billing import Billing, BillingUnavailable
from aihbot_worker.timeutil import iso


def run(c):
    return asyncio.run(c)


class Base(unittest.TestCase):
    def setUp(self):
        self.raw, self.clock = FakeD1(), Clock()
        self.db = Database(self.raw)
        self.cfg = make_config()
        self.b = Billing(self.db, self.cfg, self.clock)

    def q(self, sql, p=()):
        return [dict(zip([d[0] for d in cur.description], r)) for cur in [self.raw.c.execute(sql, p)] for r in cur.fetchall()]

    async def checkout(self, uid=42):
        p, plan = await self.b.start_checkout(uid)
        return p

    def sp(self, p, charge="chg_1", amt=None, uid=42):
        return uid, {"telegram_payment_charge_id": charge, "invoice_payload": p["telegram_payment_payload"], "currency": "XTR", "total_amount": amt or p["total_amount"]}

    async def paid(self, uid=42, charge="chg_1"):
        p = await self.checkout(uid)
        ok, _ = await self.b.pre_checkout({"id": "q", "from": {"id": uid}, "invoice_payload": p["telegram_payment_payload"], "currency": "XTR", "total_amount": p["total_amount"]})
        assert ok
        return p, await self.b.process_successful_payment(*self.sp(p, charge, uid=uid))


class TestCheckout(Base):
    def test_no_hardcoded_price_billing_disabled_without_config(self):
        b = Billing(self.db, make_config(PREMIUM_STARS_PRICE=""), self.clock)
        with self.assertRaises(BillingUnavailable):
            run(b.start_checkout(42))

    def test_pending_stored_before_invoice_and_reused(self):
        async def go():
            a = await self.checkout()
            b = await self.checkout()
            return a, b
        a, b = run(go())
        self.assertEqual(a["payment_id"], b["payment_id"])
        self.assertEqual(a["total_amount"], 250)
        self.assertEqual(a["status"], "PENDING")
        self.assertEqual(self.q("select status from billing_membership")[0]["status"], "PENDING_PAYMENT")

    def test_invoice_params_stars(self):
        async def go():
            p, plan = await self.b.start_checkout(42)
            return Billing.invoice_params(p, plan)
        prm = run(go())
        self.assertEqual(prm["currency"], "XTR")
        self.assertEqual(len(prm["prices"]), 1)

    def test_invalid_user(self):
        for bad in (0, -1, True, "5", None):
            with self.assertRaises(BillingUnavailable):
                run(self.b.start_checkout(bad))

    def test_expired_pending_replaced(self):
        async def go():
            a = await self.checkout()
            self.clock.advance(hours=2)
            return a, await self.checkout()
        a, b = run(go())
        self.assertNotEqual(a["payment_id"], b["payment_id"])
        self.assertEqual(self.q("select status from billing_payment where payment_id=?", (a["payment_id"],))[0]["status"], "EXPIRED")

    def test_suspended_blocked(self):
        run(self.checkout())
        self.raw.c.execute("update billing_membership set status='SUSPENDED'")
        with self.assertRaises(BillingUnavailable):
            run(self.b.start_checkout(42))


class TestPreCheckout(Base):
    def pc(self, p, **o):
        q = {"id": "q1", "from": {"id": 42}, "invoice_payload": p["telegram_payment_payload"], "currency": "XTR", "total_amount": 250}
        q.update(o)
        return run(self.b.pre_checkout(q))

    def test_ok_and_idempotent(self):
        p = run(self.checkout())
        self.assertEqual(self.pc(p), (True, None))
        self.assertEqual(self.pc(p), (True, None))
        self.assertEqual(len(self.q("select * from billing_audit_event where event_type='PRECHECKOUT_APPROVED'")), 1)

    def test_rejections(self):
        p = run(self.checkout())
        for over in ({"from": {"id": 43}}, {"currency": "USD"}, {"total_amount": 1}, {"total_amount": True}, {"invoice_payload": "x" * 20}, {"invoice_payload": "short"}, {"from": {"id": 0}}):
            ok, msg = self.pc(p, **over)
            self.assertFalse(ok, over)
            self.assertTrue(msg)
        self.assertFalse(run(self.b.pre_checkout("junk"))[0])
        self.assertFalse(run(self.b.pre_checkout({"from": {"id": 42}}))[0])

    def test_expired_and_not_pending(self):
        p = run(self.checkout())
        self.clock.advance(hours=3)
        self.assertFalse(self.pc(p)[0])
        self.raw.c.execute("update billing_payment set status='CANCELLED'")
        self.assertFalse(self.pc(p)[0])

    def test_db_failure_rejects_not_raises(self):
        p = run(self.checkout())
        self.raw.fail_next = Exception("D1_ERROR: Network connection lost")
        self.assertFalse(self.pc(p)[0])


class TestSuccessfulPayment(Base):
    def test_activation(self):
        p, (out, _) = run(self.paid())
        self.assertEqual(out, "ACTIVATED")
        m = self.q("select * from billing_membership")[0]
        self.assertEqual((m["status"], m["expires_at"]), ("ACTIVE", "2985-01-01"[:0] + "2026-12-31T12:00:00Z"))
        self.assertEqual(self.q("select status from billing_entitlement")[0]["status"], "ACTIVE")
        self.assertEqual(self.q("select status,telegram_charge_id from billing_payment")[0], {"status": "PAID", "telegram_charge_id": "chg_1"})
        kinds = sorted(r["kind"] for r in self.q("select kind from billing_outbox"))
        self.assertEqual(kinds, ["NOTIFY", "PROVISION"])

    def test_duplicate_is_noop(self):
        async def go():
            p, _ = await self.paid()
            before = self.q("select count(*) n from billing_audit_event")[0]["n"], self.q("select expires_at from billing_membership")[0]
            out = await self.b.process_successful_payment(*self.sp(p))
            return out, before
        (out, _), before = run(go())
        self.assertEqual(out, "DUPLICATE")
        self.assertEqual(before[0], self.q("select count(*) n from billing_audit_event")[0]["n"])
        self.assertEqual(before[1], self.q("select expires_at from billing_membership")[0])
        self.assertEqual(self.q("select count(*) n from billing_outbox")[0]["n"], 2)

    def test_concurrent_duplicates_grant_once(self):
        async def go():
            p = await self.checkout()
            await self.b.pre_checkout({"id": "q", "from": {"id": 42}, "invoice_payload": p["telegram_payment_payload"], "currency": "XTR", "total_amount": 250})
            return await asyncio.gather(*[self.b.process_successful_payment(*self.sp(p)) for _ in range(5)])
        outs = sorted(o for o, _ in run(go()))
        self.assertEqual(outs.count("ACTIVATED"), 1)
        self.assertEqual(self.q("select expires_at from billing_membership")[0]["expires_at"], "2026-12-31T12:00:00Z")

    def test_second_charge_on_same_invoice_no_extra_time(self):
        async def go():
            p, _ = await self.paid()
            return await self.b.process_successful_payment(*self.sp(p, charge="chg_2"))
        out, _ = run(go())
        self.assertEqual(out, "REVIEW")
        self.assertEqual(self.q("select expires_at from billing_membership")[0]["expires_at"], "2026-12-31T12:00:00Z")

    def test_wrong_amount_user_currency_go_to_review_no_premium(self):
        for kw in ({"amt": 1}, {"uid": 43}):
            self.setUp()
            async def go():
                p = await self.checkout()
                await self.b.pre_checkout({"id": "q", "from": {"id": 42}, "invoice_payload": p["telegram_payment_payload"], "currency": "XTR", "total_amount": 250})
                uid, sp = self.sp(p, **kw)
                return await self.b.process_successful_payment(uid, sp)
            out, _ = run(go())
            self.assertEqual(out, "REVIEW", kw)
            self.assertEqual(self.q("select status from billing_payment")[0]["status"], "REVIEW")
            self.assertEqual(self.q("select status from billing_membership")[0]["status"], "PENDING_PAYMENT")
            self.assertEqual(self.q("select count(*) n from billing_entitlement")[0]["n"], 0)

    def test_no_precheckout_goes_to_review(self):
        async def go():
            p = await self.checkout()
            return await self.b.process_successful_payment(*self.sp(p))
        self.assertEqual(run(go())[0], "REVIEW")
        self.assertEqual(self.q("select count(*) n from billing_entitlement")[0]["n"], 0)

    def test_unmatched_and_invalid(self):
        sp = {"telegram_payment_charge_id": "c", "invoice_payload": "A" * 24, "currency": "XTR", "total_amount": 250}
        self.assertEqual(run(self.b.process_successful_payment(42, sp))[0], "UNMATCHED")
        self.assertEqual(run(self.b.process_successful_payment(42, {"total_amount": True}))[0], "INVALID")
        self.assertEqual(run(self.b.process_successful_payment(0, sp))[0], "INVALID")
        self.assertEqual(self.q("select count(*) n from billing_membership")[0]["n"], 0)

    def test_renewal_extends_from_expiry(self):
        async def go():
            await self.paid(charge="c1")
            self.clock.advance(days=10)
            await self.b.cancel_pending(0, 42) if False else None
            return await self.paid(charge="c2")
        _, (out, _) = run(go())
        self.assertEqual(out, "RENEWED")
        self.assertEqual(self.q("select expires_at from billing_membership")[0]["expires_at"], "2027-01-30T12:00:00Z")

    def test_late_payment_after_expiry_of_invoice_still_verified(self):
        async def go():
            p = await self.checkout()
            await self.b.pre_checkout({"id": "q", "from": {"id": 42}, "invoice_payload": p["telegram_payment_payload"], "currency": "XTR", "total_amount": 250})
            self.clock.advance(hours=3)
            await self.b.expire_invoices()
            return await self.b.process_successful_payment(*self.sp(p))
        self.assertEqual(run(go())[0], "ACTIVATED")

    def test_suspended_extends_time_but_no_entitlement(self):
        async def go():
            p = await self.checkout()
            await self.b.pre_checkout({"id": "q", "from": {"id": 42}, "invoice_payload": p["telegram_payment_payload"], "currency": "XTR", "total_amount": 250})
            self.raw.c.execute("update billing_membership set status='SUSPENDED'")
            return await self.b.process_successful_payment(*self.sp(p))
        run(go())
        self.assertEqual(self.q("select status from billing_membership")[0]["status"], "SUSPENDED")
        self.assertEqual(self.q("select count(*) n from billing_entitlement")[0]["n"], 0)
        self.assertEqual([r["kind"] for r in self.q("select kind from billing_outbox")], ["NOTIFY"])

    def test_db_failure_commits_nothing_then_retry_succeeds(self):
        async def go():
            p = await self.checkout()
            await self.b.pre_checkout({"id": "q", "from": {"id": 42}, "invoice_payload": p["telegram_payment_payload"], "currency": "XTR", "total_amount": 250})
            self.raw.fail_next = Exception("D1_ERROR: Network connection lost")
            # the first read raises; nothing was written
            try:
                await self.b.process_successful_payment(*self.sp(p))
            except D1Error as e:
                err = e
            mid = self.q("select status from billing_payment")[0]["status"]
            return err, mid, await self.b.process_successful_payment(*self.sp(p))
        err, mid, (out, _) = run(go())
        self.assertTrue(err.transient)
        self.assertEqual(mid, "PENDING")
        self.assertEqual(out, "ACTIVATED")

    def test_batch_is_atomic_when_a_statement_fails(self):
        async def go():
            p = await self.checkout()
            await self.b.pre_checkout({"id": "q", "from": {"id": 42}, "invoice_payload": p["telegram_payment_payload"], "currency": "XTR", "total_amount": 250})
            # sabotage: an outbox row with the key the batch will insert is fine (INSERT OR IGNORE); break the membership upsert instead
            self.raw.c.execute("create trigger boom before insert on billing_audit_event when new.event_type='MEMBERSHIP_ACTIVATED' begin select raise(abort,'boom'); end")
            try:
                await self.b.process_successful_payment(*self.sp(p))
            except D1Error:
                pass
        run(go())
        self.assertEqual(self.q("select status,telegram_charge_id from billing_payment")[0], {"status": "PENDING", "telegram_charge_id": None})
        self.assertEqual(self.q("select count(*) n from billing_membership where status='ACTIVE'")[0]["n"], 0)
        self.assertEqual(self.q("select count(*) n from billing_entitlement")[0]["n"], 0)


class TestSchemaGuards(Base):
    def test_triggers_enforced(self):
        p, _ = run(self.paid())
        for sql in ("delete from billing_payment", "update billing_payment set total_amount=1", "update billing_payment set status='PENDING'",
                    "update billing_payment set telegram_charge_id='other'", "update billing_audit_event set event_type='x'", "delete from billing_audit_event"):
            with self.assertRaises(Exception, msg=sql):
                self.raw.c.execute(sql)

    def test_audit_has_no_secrets(self):
        run(self.paid())
        blob = json.dumps(self.q("select * from billing_audit_event"))
        self.assertNotIn(self.cfg.bot_token, blob)
        self.assertNotIn("invoice_payload", blob)


class TestExpiry(Base):
    def test_membership_expires_and_revoke_queued_once(self):
        async def go():
            await self.paid()
            self.clock.advance(days=31)
            a = await self.b.expire_memberships()
            b = await self.b.expire_memberships()
            return a, b
        a, b = run(go())
        self.assertEqual((a, b), (1, 0))
        self.assertEqual(self.q("select status from billing_membership")[0]["status"], "EXPIRED")
        self.assertEqual(self.q("select status from billing_entitlement")[0]["status"], "EXPIRED")
        self.assertEqual(len(self.q("select * from billing_outbox where kind='REVOKE'")), 1)


if __name__ == "__main__":
    unittest.main()
