"""Brief 15 integration suite: Phase 3 records; Phase 2 lifecycle; Phase 4 bot; Phase 5 entitlement boundary;
migrations; Telegram transport abstraction; config."""
import glob, json, re, sqlite3, unittest
from pathlib import Path
from helpers import *
from aihpub import channels, eligibility, store, worker
from aihpub.config import ConfigError, PubConfig
from aihpub.publisher import TelegramPublisher
from aihpub.service import PublishingService
from aihpub.states import PublishingError
from aihbot.timeutil import iso, utcnow


class Phase3Integration(unittest.TestCase):
    def test_real_research_state_gives_an_honest_empty_queue(self):
        """The committed Phase 3 exports (13 tools, 0 VERIFIED claims, editorial RESEARCHING) qualify for nothing."""
        conn = db()
        tools_dir = Path(__file__).resolve().parents[2] / "research-engine" / "research-data" / "tools"
        self.assertEqual(len(glob.glob(str(tools_dir / "*.json"))), 13)
        now = utcnow()
        for f in sorted(glob.glob(str(tools_dir / "*.json"))):
            d = json.load(open(f))
            conn.execute("INSERT INTO tool(tool_id,name,slug,official_website_url,developer_name,primary_category,product_type,"
                         "is_illustrative,research_status,verification_status,editorial_status,record_json,created_at,updated_at) "
                         "VALUES(?,?,?,?,?,?,?,0,'COMPLETE',?,?,?,?,?)",
                         (d["tool_id"], d["name"], d["slug"], d["official_website_url"], d.get("developer_name"),
                          d["primary_category"], d["product_type"], d["verification_status"], d["editorial_status"],
                          json.dumps(d.get("record", {})), iso(now), iso(now)))
        self.assertEqual(eligibility.eligible_subjects(conn, now), {"tool_ids": [], "workflow_ids": []})

    def test_engine_tables_are_read_only_for_publishing(self):
        conn = db()
        for sql in ("INSERT INTO tool(tool_id,name,slug,official_website_url,primary_category,product_type,created_at,updated_at) "
                    "VALUES('TL-1','x','x','https://x.co','c','WEB_APP','2026-01-01','2026-01-01')",
                    "UPDATE claim SET state='VERIFIED'", "DELETE FROM source",
                    "INSERT INTO billing_membership(user_id,plan_id,status,created_at,updated_at) VALUES(1,'p','ACTIVE','a','b')",
                    "UPDATE billing_payment SET status='REFUNDED'", "INSERT INTO billing_entitlement(user_id) VALUES(1)"):
            with self.assertRaises(store.WriteGuardError, msg=sql[:40]):
                store.write(conn, sql)

    def test_no_aih_source_imports_billing_or_membership_modules(self):
        """Static guard: Phase 6 code never touches payment, membership, refund or provisioning services."""
        bad = re.compile(r"aihbot\.(membership|payments|refunds|provisioning|billing|plans)|apply_paid_period|"
                         r"(INSERT INTO|UPDATE|DELETE FROM)\s+billing_")
        for f in glob.glob(str(Path(__file__).resolve().parents[1] / "aihpub" / "*.py")):
            if f.endswith("_deps.py"):
                continue
            self.assertIsNone(bad.search(open(f).read()), f)

    def test_phase4_bot_behavior_unchanged_by_publishing_tables(self):
        conn = db()
        from aihbot.content import ContentService
        from aihbot.access import AccessPolicy, NoEntitlements
        cs = ContentService(conn, AccessPolicy(NoEntitlements()))
        self.assertFalse(cs.access.can_read_full(12345, "PREMIUM"))
        t = make_tool(conn)
        pid, svc = approved_publication(conn, cfg(), tools=[t])
        svc.enqueue_now(ADMIN, pid)
        worker.process_due(conn, TelegramPublisher(FakeClient(), PREMIUM_CID), cfg())
        # publishing ran; the bot still serves the same eligibility view and nobody gained premium
        self.assertTrue(cs.access.can_read_full(12345, "PUBLIC"))
        self.assertFalse(cs.access.can_read_full(12345, "PREMIUM"))
        self.assertEqual(conn.execute("SELECT count(*) FROM billing_membership").fetchone()[0], 0)
        self.assertEqual(conn.execute("SELECT count(*) FROM billing_payment").fetchone()[0], 0)
        self.assertEqual(conn.execute("SELECT count(*) FROM billing_entitlement").fetchone()[0], 0)

    def test_entitlement_boundary_check(self):
        conn = db()
        c = cfg()
        self.assertEqual(channels.check_entitlement_boundary(conn, c), [])
        c2 = cfg(premium_channel_id="")
        conn.execute("INSERT INTO billing_plan(plan_id,name,description,stars_price,duration_days,currency,is_active,created_at,updated_at) "
                     "VALUES('ai-insider','AI Insider','d',100,30,'XTR',1,'a','b')")
        findings = channels.check_entitlement_boundary(conn, c2)
        self.assertEqual(len(findings), 1)


class Migrations(unittest.TestCase):
    def test_migration_is_additive_and_idempotent(self):
        conn = store.open_db(":memory:")
        conn.executescript((Path(__file__).resolve().parents[1] / "aihpub" / "schema.sql").read_text())   # twice: no error
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for t in ("pub_publication", "pub_approval", "pub_target", "pub_job", "pub_history", "pub_correction",
                  "tool", "claim", "source", "bot_user", "billing_payment", "billing_membership"):
            self.assertIn(t, tables)

    def test_file_backed_migration_roundtrip(self):
        import tempfile, os
        path = os.path.join(tempfile.mkdtemp(), "t.db")
        c1 = store.open_db(path)
        make_tool(c1)
        c1.commit()
        c1.close()
        c2 = store.open_db(path)     # reopen: schema re-applies without data loss
        self.assertEqual(c2.execute("SELECT count(*) FROM tool").fetchone()[0], 1)
        c2.close()


class TransportAbstraction(unittest.TestCase):
    def test_publisher_outcome_classification(self):
        from aihbot.telegram import TelegramError
        class C:
            def __init__(self, exc=None): self.exc = exc
            def send_message(self, cid, text):
                if self.exc: raise self.exc
                return {"message_id": 42}
        pub = TelegramPublisher(C())
        self.assertEqual(pub.send(PUBLIC_CID, "TOOL_DISCOVERY", body_for("TOOL_DISCOVERY"))[:2], ("SENT", 42))
        for exc, want in ((TelegramError("net", None), "UNCERTAIN"), (TelegramError("rl", 429), "RETRYABLE"),
                          (TelegramError("boom", 500), "RETRYABLE"), (TelegramError("no admin", 403), "PERMANENT"),
                          (TelegramError("bad", 400), "PERMANENT")):
            self.assertEqual(TelegramPublisher(C(exc)).send(PUBLIC_CID, "TOOL_DISCOVERY", body_for("TOOL_DISCOVERY"))[0], want)

    def test_channel_health_check(self):
        c = cfg()
        report = channels.health_check(FakeClient(["ok", "ok"]), c)
        self.assertTrue(report["channels"]["PUBLIC"]["ok"])
        self.assertTrue(report["channels"]["PREMIUM"]["ok"])
        report = channels.health_check(FakeClient(["notadmin"]), cfg(premium_channel_id=""))
        self.assertFalse(report["channels"]["PUBLIC"]["ok"])
        self.assertFalse(report["channels"]["PREMIUM"]["configured"])


class Config(unittest.TestCase):
    def test_env_parsing_and_enabled_gate(self):
        e = {"AIH_PUB_PUBLIC_CHANNEL_ID": "@aih_public", "AIH_PUB_PREMIUM_CHANNEL_ID": "-1009999999999",
             "AIH_ADMIN_USER_IDS": "9001,9002", "AIH_PUB_TIMEZONE": "Africa/Cairo", "AIH_PUB_ENABLED": "true",
             "AIH_PUB_MAX_ATTEMPTS": "5"}
        c = PubConfig.from_env(e)
        self.assertEqual((c.public_channel_id, c.premium_channel_id, c.max_attempts), ("@aih_public", "-1009999999999", 5))
        self.assertTrue(c.enabled)
        self.assertEqual(c.admin_user_ids, frozenset({9001, 9002}))
        c2 = PubConfig.from_env({})
        self.assertFalse(c2.enabled)                     # production publishing is off by default
        with self.assertRaises(ConfigError):
            PubConfig.from_env({"AIH_PUB_ENABLED": "true"})        # enabled without admins refused
        with self.assertRaises(ConfigError):
            PubConfig.from_env({"AIH_ADMIN_USER_IDS": "abc"})
        with self.assertRaises(ConfigError):
            PubConfig.from_env({"AIH_PUB_MAX_ATTEMPTS": "99"})
        # Phase 5 premium channel env is reused when the Phase 6 one is unset
        c3 = PubConfig.from_env({"AIH_PREMIUM_CHANNEL_ID": "-1008888888888"})
        self.assertEqual(c3.premium_channel_id, "-1008888888888")

    def test_describe_masks_premium_channel(self):
        c = cfg()
        d = c.describe()
        self.assertNotIn(PREMIUM_CID, str(d))
        self.assertTrue(d["premium_channel_configured"])


if __name__ == "__main__":
    unittest.main()
