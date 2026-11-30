"""Phase 8 security regression tests. One test per confirmed finding (P8-F01..P8-F08).
Classification of every test: REAL UNIT (real code, in-memory SQLite, no network) unless the docstring says MOCKED INTEGRATION
(real code against a fake HTTP opener or fake client; nothing here talks to Telegram, an LLM or the internet)."""
import datetime as dt, io, json, unittest, urllib.error
from loader import load

ph = load("p8_pub_helpers", "publishing/tests/helpers.py")
rh = load("p8_res_helpers", "research-engine/tests/helpers.py")
dh = load("p8_dash_helpers", "admin-dashboard/tests/dhelpers.py")

from aihpub.config import PubConfig
from aihpub.service import PublishingService
from aihpub import worker
from aihbot.timeutil import iso, utcnow
from aihbot.telegram import TelegramClient
from aihbot.outbox import Outbox
from aihbot import billing_store
from aihbot.store import open_db
from aih import claims, llm
from aih.sources import SHARED_HOSTS, add_source
from aih.urlsafe import validate_target, UnsafeURL

TOKEN = "123456789:" + "A" * 35


class P8F01PublishingFailsClosed(unittest.TestCase):
    """REAL UNIT. P8-F01: an empty or missing admin allowlist must authorise nobody."""
    def test_empty_allowlist_denies(self):
        svc = PublishingService(ph.db(), PubConfig(public_channel_id=ph.PUBLIC_CID, premium_channel_id=ph.PREMIUM_CID, admin_user_ids=frozenset()))
        with self.assertRaises(PermissionError): svc._admin(424242)

    def test_missing_config_denies(self):
        with self.assertRaises(PermissionError): PublishingService(ph.db(), None)._admin(424242)

    def test_listed_admin_still_allowed(self):
        c = ph.cfg(); svc = PublishingService(ph.db(), c)
        svc._admin(ph.ADMIN)


class P8F02NoBlindSendMessageRetry(unittest.TestCase):
    """MOCKED INTEGRATION (fake HTTP opener). P8-F02: sendMessage must not be retried after a timeout or 5xx."""
    def test_timeout_is_not_retried(self):
        calls = []
        def op(req, timeout): calls.append(1); raise TimeoutError()
        c = TelegramClient(TOKEN, opener=op, sleep=lambda s: None)
        with self.assertRaises(Exception): c.send_message(-1001234567, "post")
        self.assertEqual(len(calls), 1)

    def test_502_is_not_retried(self):
        calls = []
        def op(req, timeout):
            calls.append(1); raise urllib.error.HTTPError("u", 502, "bad", {}, io.BytesIO(b'{"ok":false,"error_code":502,"description":"Bad Gateway"}'))
        c = TelegramClient(TOKEN, opener=op, sleep=lambda s: None)
        with self.assertRaises(Exception): c.send_message(-1001234567, "post")
        self.assertEqual(len(calls), 1)

    def test_429_is_still_retried(self):
        calls = []
        class R:
            def __enter__(s): return s
            def __exit__(s, *a): return False
            def read(s): return b'{"ok":true,"result":{"message_id":5}}'
        def op(req, timeout):
            calls.append(1)
            if len(calls) == 1:
                raise urllib.error.HTTPError("u", 429, "slow", {}, io.BytesIO(b'{"ok":false,"error_code":429,"description":"x","parameters":{"retry_after":1}}'))
            return R()
        c = TelegramClient(TOKEN, opener=op, sleep=lambda s: None)
        c.send_message(-1001234567, "post")
        self.assertEqual(len(calls), 2)


class P8F03RecoveryDoesNotResend(unittest.TestCase):
    """REAL UNIT. P8-F03: an interrupted SENDING target with no message id must be held UNCERTAIN, never re-sent."""
    def test_interrupted_send_is_uncertain_and_not_resent(self):
        conn = ph.db(); cfg = ph.cfg()
        pid, svc = ph.approved_publication(conn, cfg)
        svc.enqueue_now(ph.ADMIN, pid)
        conn.execute("UPDATE pub_job SET status='RUNNING', last_attempt_at=?", (iso(utcnow() - dt.timedelta(hours=1)),))
        conn.execute("UPDATE pub_target SET status='SENDING'")
        self.assertEqual(worker.recover_interrupted(conn, stale_seconds=600), 1)
        self.assertEqual(conn.execute("SELECT status FROM pub_target").fetchone()[0], "UNCERTAIN")
        self.assertEqual(conn.execute("SELECT status FROM pub_job").fetchone()[0], "UNCERTAIN")
        class Pub:
            calls = 0
            def send(s, *a): s.calls += 1; return ("SENT", 1, None)
        p = Pub(); worker.process_due(conn, p, cfg)
        self.assertEqual(p.calls, 0)


class P8F04PoisonOutboxJob(unittest.TestCase):
    """REAL UNIT (fake Telegram client). P8-F04: a malformed job must not block later jobs."""
    def test_bad_job_does_not_block_queue(self):
        conn = open_db(":memory:"); billing_store.migrate(conn); t = iso(utcnow())
        ins = "INSERT INTO billing_outbox(dedupe_key,kind,user_id,payload_json,next_attempt_at,created_at,updated_at) VALUES(?,?,?,?,?,?,?)"
        conn.execute(ins, ("a", "NOTIFY", 1, "{}", t, t, t))
        conn.execute(ins, ("b", "NOTIFY", 2, '{"text":"hi"}', t, t, t)); conn.commit()
        class C:
            sent = []
            def send_message(s, *a, **k): s.sent.append(a[0])
        c = C(); ob = Outbox(conn, c, None)
        ob.run()
        self.assertEqual(conn.execute("SELECT status FROM billing_outbox WHERE dedupe_key='b'").fetchone()[0], "DONE")
        self.assertEqual(c.sent, [2])


class P8F05DisputedClaimUpdatesToolStatus(unittest.TestCase):
    """REAL UNIT. P8-F05: contradicting evidence must refresh the tool verification status."""
    def test_contradiction_refreshes_tool(self):
        c = rh.connect(); tid = rh.make_tool(c); sid = rh.make_source(c, tid)
        cid = claims.propose_claim(c, tid, "pricing_details.plans", "Pro costs 20 dollars per month", {"x": 1}, sid, ["$20/month"])
        claims.verify_claim(c, cid, "human:sief", True)
        sid2 = rh.make_source(c, tid, url="https://demotool.dev/other", text="Pro costs $30/month now")
        claims.add_corroboration(c, cid, sid2, "$30/month", role="CONTRADICTING")
        self.assertEqual(c.execute("SELECT state FROM claim WHERE claim_id=?", (cid,)).fetchone()[0], "DISPUTED")
        self.assertEqual(c.execute("SELECT verification_status FROM tool WHERE tool_id=?", (tid,)).fetchone()[0], claims.derive_tool_status(c, tid))


class P8F06LlmSpendingCap(unittest.TestCase):
    """MOCKED INTEGRATION (fake LLM transport). P8-F06: the cap must hold without price settings and reject nan/inf/negative."""
    ENV = {"AIH_LLM_BASE_URL": "https://x.example", "AIH_LLM_API_KEY": "k", "AIH_LLM_MODEL": "m", "AIH_LLM_MAX_USD": "0.01"}

    def test_cap_enforced_without_prices(self):
        calls = []
        def tr(url, payload, headers, timeout):
            calls.append(1); return {"choices": [{"message": {"content": '{"claims":[]}'}}], "usage": {"prompt_tokens": 10**6, "completion_tokens": 10**6}}
        p = llm.OpenAICompatibleProvider(self.ENV, transport=tr)
        p.complete_json("s", "u", {})
        with self.assertRaises(llm.ProviderError): p.complete_json("s", "u", {})
        self.assertEqual(len(calls), 1)

    def test_bad_caps_rejected(self):
        for cap in ("nan", "inf", "-1", "0"):
            with self.assertRaises(llm.ProviderError, msg=cap): llm.OpenAICompatibleProvider(dict(self.ENV, AIH_LLM_MAX_USD=cap))


class P8F07SharedHostsAreNotOfficial(unittest.TestCase):
    """REAL UNIT. P8-F07: an attacker subdomain on a shared hosting suffix must not pass the official-domain check (S-2)."""
    def test_suffixes_listed(self):
        for h in ("vercel.app", "github.io", "netlify.app", "pages.dev", "herokuapp.com"): self.assertIn(h, SHARED_HOSTS)

    def test_attacker_subdomain_rejected_as_official(self):
        from aih.db import ValidationError
        c = rh.connect(); tid = rh.make_tool(c)
        c.execute("UPDATE tool SET official_website_url=? WHERE tool_id=?", ("https://official.vercel.app/", tid))
        with self.assertRaises(ValidationError):
            add_source(c, tid, "https://evil.vercel.app/pricing", "OFFICIAL_PRICING", "Evil", content_text="Pro $1")


class P8F08HostnameAndBodyHardening(unittest.TestCase):
    """REAL UNIT. P8-F08: unusual hostnames and negative Content-Length are rejected (defence in depth)."""
    def test_unusual_hostnames_rejected(self):
        for u in ("https://exa%6dple.com/", "https://exämple.com/", "https://ex ample.com/"):
            with self.assertRaises(Exception, msg=u): validate_target(u, resolver=lambda h: ["93.184.216.34"])

    def test_normal_hostname_accepted(self):
        validate_target("https://docs.example.com/p", resolver=lambda h: ["93.184.216.34"])

    def test_negative_content_length_is_400(self):
        e = dh.Env(); app = dh.build_app(e.cfg, e.conn, e.pubcfg, e.clock)[0]
        out = {}
        env = {"REQUEST_METHOD": "POST", "PATH_INFO": "/login", "QUERY_STRING": "", "wsgi.input": io.BytesIO(b"x"), "CONTENT_LENGTH": "-1", "HTTP_COOKIE": "", "REMOTE_ADDR": "9.9.9.9"}
        b"".join(app(env, lambda s, h: out.update(s=s)))
        self.assertTrue(out["s"].startswith("400"), out["s"])


if __name__ == "__main__":
    unittest.main()
