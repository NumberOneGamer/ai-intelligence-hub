import asyncio, json, unittest
from fakes import FakeD1, FakeTelegram, Clock, make_config
from aihbot_worker.db import Database
from aihbot_worker.webhook import Webhook
from aihbot_worker.telegram import TelegramError, TelegramClient


def run(c):
    return asyncio.run(c)


class T(unittest.TestCase):
    def setUp(self):
        self.raw, self.clock, self.tg = FakeD1(), Clock(), FakeTelegram()
        self.cfg = make_config()
        self.w = Webhook(Database(self.raw), self.tg, self.cfg, self.clock)
        self.h = {"x-telegram-bot-api-secret-token": "s3cret-value"}

    def post(self, body, headers=None, method="POST"):
        b = body if isinstance(body, str) else json.dumps(body)
        return run(self.w.handle(method, self.h if headers is None else headers, b))

    def q(self, sql, p=()):
        cur = self.raw.c.execute(sql, p)
        return [dict(zip([d[0] for d in cur.description], r)) for r in cur.fetchall()]

    def msg(self, uid, text, update_id=1, chat_type="private"):
        return {"update_id": update_id, "message": {"message_id": 1, "from": {"id": 7}, "chat": {"id": 7, "type": chat_type}, "text": text}}

    def test_method_secret_json(self):
        self.assertEqual(self.post({}, method="GET")[0], 405)
        self.assertEqual(self.post({"update_id": 1}, headers={})[0], 403)
        self.assertEqual(self.post({"update_id": 1}, headers={"x-telegram-bot-api-secret-token": "wrong"})[0], 403)
        self.assertEqual(self.post("{not json")[0], 400)
        self.assertEqual(self.post({"update_id": "1"})[0], 400)
        self.assertEqual(self.post([1])[0], 400)
        self.assertEqual(self.post("x" * 300000)[0], 413)
        self.assertEqual(self.tg.calls, [])

    def test_fail_closed_without_secret(self):
        w = Webhook(Database(self.raw), self.tg, make_config(TELEGRAM_WEBHOOK_SECRET=""), self.clock)
        self.assertEqual(run(w.handle("POST", {"x-telegram-bot-api-secret-token": ""}, '{"update_id":1}'))[0], 503)

    def test_dedupe_update_id(self):
        self.assertEqual(self.post(self.msg(7, "/help"))[1], "ok")
        self.assertEqual(self.post(self.msg(7, "/help"))[1], "duplicate")
        self.assertEqual(self.tg.methods().count("sendMessage"), 1)

    def test_membership_sends_invoice_and_stores_pending_first(self):
        self.assertEqual(self.post(self.msg(7, "/membership"))[0], 200)
        self.assertEqual(self.tg.methods(), ["sendInvoice"])
        self.assertEqual(self.q("select status from billing_payment")[0]["status"], "PENDING")

    def test_group_chat_ignored(self):
        self.post(self.msg(7, "/membership", chat_type="group"))
        self.assertEqual(self.tg.calls, [])

    def test_db_failure_returns_5xx_and_retry_works(self):
        self.raw.fail_next = Exception("D1_ERROR: Network connection lost")
        self.assertEqual(self.post(self.msg(7, "/help", 5))[0], 500)
        self.assertEqual(self.q("select count(*) n from processed_update")[0]["n"], 0)
        self.assertEqual(self.post(self.msg(7, "/help", 5))[0], 200)

    def test_telegram_failure_returns_5xx_and_releases_claim(self):
        self.tg.fail["sendMessage"] = TelegramError(502, "bad gateway")
        self.assertEqual(self.post(self.msg(7, "/help", 6))[0], 500)
        self.tg.fail.clear()
        self.assertEqual(self.post(self.msg(7, "/help", 6))[1], "ok")

    def test_in_flight_duplicate_gets_retry_status(self):
        self.raw.c.execute("insert into processed_update values(9,'PROCESSING',?,NULL)", ("2026-12-01T12:00:00Z",))
        self.assertEqual(self.post(self.msg(7, "/help", 9))[0], 503)
        self.clock.advance(minutes=5)
        self.assertEqual(self.post(self.msg(7, "/help", 9))[0], 200)

    def full_payment(self):
        self.post(self.msg(7, "/membership", 1))
        payload = self.q("select telegram_payment_payload p from billing_payment")[0]["p"]
        pc = {"update_id": 2, "pre_checkout_query": {"id": "pcq1", "from": {"id": 7}, "currency": "XTR", "total_amount": 250, "invoice_payload": payload}}
        r1 = self.post(pc)
        sp = {"update_id": 3, "message": {"message_id": 2, "from": {"id": 7}, "chat": {"id": 7, "type": "private"},
              "successful_payment": {"currency": "XTR", "total_amount": 250, "invoice_payload": payload, "telegram_payment_charge_id": "tgc1"}}}
        return r1, sp

    def test_precheckout_answered_inline_then_payment_idempotent(self):
        r1, sp = self.full_payment()
        self.assertEqual(r1[0], 200)
        ans = [p for m, p in self.tg.calls if m == "answerPreCheckoutQuery"]
        self.assertEqual(ans, [{"id": "pcq1", "ok": True, "error": None}])
        self.assertEqual(self.post(sp)[0], 200)
        sp2 = json.loads(json.dumps(sp)); sp2["update_id"] = 99            # Telegram re-delivered under a NEW update_id: charge id dedupe
        self.assertEqual(self.post(sp2)[0], 200)
        self.assertEqual(self.q("select count(*) n from billing_membership where status='ACTIVE'")[0]["n"], 1)
        self.assertEqual(self.q("select expires_at from billing_membership")[0]["expires_at"], "2026-12-31T12:00:00Z")

    def test_precheckout_rejected_for_bad_amount(self):
        self.post(self.msg(7, "/membership", 1))
        payload = self.q("select telegram_payment_payload p from billing_payment")[0]["p"]
        self.post({"update_id": 2, "pre_checkout_query": {"id": "x", "from": {"id": 7}, "currency": "XTR", "total_amount": 5, "invoice_payload": payload}})
        ans = [p for m, p in self.tg.calls if m == "answerPreCheckoutQuery"][0]
        self.assertFalse(ans["ok"])

    def test_payment_db_failure_is_5xx_not_lost(self):
        _, sp = self.full_payment()
        self.raw.fail_next = Exception("D1_ERROR: D1 DB is overloaded")
        self.assertEqual(self.post(sp)[0], 500)
        self.assertEqual(self.q("select status from billing_payment")[0]["status"], "PENDING")
        self.assertEqual(self.post(sp)[0], 200)
        self.assertEqual(self.q("select status from billing_payment")[0]["status"], "PAID")

    def test_join_request_approves_only_entitled(self):
        _, sp = self.full_payment(); self.post(sp)
        jr = lambda i, u: {"update_id": i, "chat_join_request": {"from": {"id": u}, "chat": {"id": -1001}}}
        self.post(jr(10, 7)); self.post(jr(11, 8))
        self.assertEqual([m for m in self.tg.methods() if "JoinRequest" in m], ["approveChatJoinRequest", "declineChatJoinRequest"])

    def test_join_request_other_chat_ignored(self):
        self.post({"update_id": 1, "chat_join_request": {"from": {"id": 7}, "chat": {"id": -999}}})
        self.assertEqual(self.tg.calls, [])

    def test_client_never_leaks_token(self):
        async def post(url, body):
            raise RuntimeError(url)
        c = TelegramClient("123456:SECRETSECRETSECRETSECRET1234", post)
        with self.assertRaises(TelegramError) as cm:
            run(c.call("sendMessage", {}))
        self.assertNotIn("SECRET", str(cm.exception) + cm.exception.description)
        async def post2(url, body):
            return 401, '{"ok":false,"error_code":401,"description":"bad 123456:SECRETSECRETSECRETSECRET1234"}'
        with self.assertRaises(TelegramError) as cm:
            run(TelegramClient("123456:SECRETSECRETSECRETSECRET1234", post2).call("getMe"))
        self.assertNotIn("SECRETSECRET", cm.exception.description)


if __name__ == "__main__":
    unittest.main()
