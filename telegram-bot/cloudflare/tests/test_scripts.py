import contextlib, io, os, sqlite3, subprocess, sys, tempfile, unittest
from fakes import FakeD1, HERE

SCRIPTS = os.path.join(HERE, "..", "scripts")
sys.path.insert(0, SCRIPTS)
import export_sqlite_to_d1 as ex
import load_content_to_d1 as lc


class ContentLoad(unittest.TestCase):
    def tools(self, d):
        import json
        for slug, state in (("alpha", "PROPOSED"), ("beta", "UNKNOWN")):
            json.dump({"tool_id": "TL-" + slug, "name": slug.title(), "slug": slug, "official_website_url": "https://example.com",
                       "developer_name": "X", "primary_category": "writing", "verification_status": "UNVERIFIED",
                       "editorial_status": "RESEARCHING", "record": {"pricing_model": "FREEMIUM", "use_case_summary": "A helper."},
                       "sources": [{"source_id": "SRC-1"}],
                       "claims": [{"claim_id": "C-" + slug, "tool_id": "TL-" + slug, "field_path": "free_plan_available",
                                   "statement": "Has a free plan.", "state": state}]},
                      open(os.path.join(d, slug + ".json"), "w"))

    def test_load_marks_nothing_verified_and_never_overwrites_a_verified_claim(self):
        with tempfile.TemporaryDirectory() as d:
            self.tools(d)
            tools, claims, warn = lc.load(d)
            self.assertEqual((len(tools), len(claims)), (2, 4))          # one description claim synthesised per tool
            self.assertFalse([c for c in claims if c["state"] == "VERIFIED"])
            raw = FakeD1()
            raw.c.executescript(lc.emit(tools, claims))
            self.assertEqual(raw.c.execute("select count(*) from tool").fetchone()[0], 2)
            self.assertEqual(raw.c.execute("select count(*) from claim where state='VERIFIED'").fetchone()[0], 0)
            self.assertEqual(raw.c.execute("select count(*) from claim where field_path='description'").fetchone()[0], 2)
            raw.c.execute("update claim set state='VERIFIED', verified_at='2026-12-01T00:00:00Z' where claim_id='C-alpha'")
            raw.c.executescript(lc.emit(*lc.load(d)[:2]))               # a re-run must not undo the owner's verification
            self.assertEqual(raw.c.execute("select state from claim where claim_id='C-alpha'").fetchone()[0], "VERIFIED")

    def test_approved_tool_row_is_not_replaced_by_a_reload(self):
        with tempfile.TemporaryDirectory() as d:
            self.tools(d)
            raw = FakeD1()
            raw.c.executescript(lc.emit(*lc.load(d)[:2]))
            raw.c.execute("update tool set editorial_status='APPROVED' where slug='alpha'")
            raw.c.executescript(lc.emit(*lc.load(d)[:2]))
            self.assertEqual(raw.c.execute("select editorial_status from tool where slug='alpha'").fetchone()[0], "APPROVED")


class T(unittest.TestCase):
    def mk(self, path, charge_dup=False):
        c = sqlite3.connect(path)
        c.executescript(open(os.path.join(HERE, "..", "..", "aihbot", "billing_schema.sql")).read())
        c.executescript(open(os.path.join(HERE, "..", "..", "aihbot", "schema.sql")).read().split("-- Section B")[0])
        c.execute("insert into billing_plan values('premium30','AIH','d',250,30,'XTR',1,'t','t')")
        c.execute("insert into billing_payment(internal_reference,user_id,plan_id,duration_days,telegram_payment_payload,telegram_charge_id,currency,total_amount,status,created_at,expires_at,paid_at,updated_at) values('R1',5,'premium30',30,'abcdefghijklmnopqrst','c1','XTR',250,'PAID','t','t','2026-01-01T00:00:00Z','t')")
        c.execute("insert into bot_user values(5,'t','t','ACTIVE',0)")
        c.commit(); c.close()

    def test_export_roundtrip_into_worker_schema(self):
        with tempfile.TemporaryDirectory() as d:
            src, out = d + "/s.db", d + "/o.sql"
            self.mk(src)
            counts = ex.export(src, out)
            self.assertEqual((counts["billing_payment"], counts["bot_user"]), (1, 1))
            raw = FakeD1()
            raw.c.executescript(open(out).read())
            self.assertEqual(raw.c.execute("select status, fulfilled_at from billing_payment").fetchone(), ("PAID", "2026-01-01T00:00:00Z"))

    def test_export_refuses_paid_without_charge(self):
        with tempfile.TemporaryDirectory() as d:
            self.mk(d + "/s.db")
            c = sqlite3.connect(d + "/s.db"); c.execute("drop trigger billing_payment_charge_once"); c.execute("update billing_payment set telegram_charge_id=NULL"); c.commit(); c.close()
            with self.assertRaises(SystemExit):
                ex.export(d + "/s.db", d + "/o.sql")
            self.assertFalse(os.path.exists(d + "/o.sql"))

    def run_ops(self, *a, env=None):
        e = dict(os.environ, **(env or {}))
        e.pop("TELEGRAM_BOT_TOKEN", None) if not (env and "TELEGRAM_BOT_TOKEN" in env) else None
        return subprocess.run([sys.executable, os.path.join(SCRIPTS, "webhook_ops.py"), *a], capture_output=True, text=True, env=e)

    def test_webhook_ops_dry_run_default_masks_secrets_and_keeps_pending(self):
        r = self.run_ops("set", "https://x.example.workers.dev/webhook", env={"TELEGRAM_BOT_TOKEN": "111111:TOKENTOKENTOKENTOKENTOKEN", "TELEGRAM_WEBHOOK_SECRET": "a" * 24})
        self.assertEqual(r.returncode, 0)
        self.assertIn("DRY RUN", r.stdout)
        self.assertNotIn("TOKENTOKEN", r.stdout + r.stderr)
        self.assertNotIn("a" * 24, r.stdout)
        d = self.run_ops("delete")
        self.assertIn('"drop_pending_updates": false', d.stdout)
        self.assertIn('"drop_pending_updates": true', self.run_ops("delete", "--drop-pending-updates").stdout)

    def test_webhook_ops_rejects_bad_input(self):
        self.assertNotEqual(self.run_ops("set", "http://insecure/webhook", env={"TELEGRAM_WEBHOOK_SECRET": "a" * 24}).returncode, 0)
        self.assertNotEqual(self.run_ops("set", "https://x/webhook", env={"TELEGRAM_WEBHOOK_SECRET": "short"}).returncode, 0)
        self.assertNotEqual(self.run_ops("info", "--execute").returncode, 0)     # no token: refuses, sends nothing


if __name__ == "__main__":
    unittest.main()
