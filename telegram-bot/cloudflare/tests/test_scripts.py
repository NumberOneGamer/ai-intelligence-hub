import contextlib, io, os, sqlite3, subprocess, sys, tempfile, unittest
from fakes import FakeD1, HERE

SCRIPTS = os.path.join(HERE, "..", "scripts")
sys.path.insert(0, SCRIPTS)
import export_sqlite_to_d1 as ex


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
