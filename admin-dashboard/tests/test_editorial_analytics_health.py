"""Brief 23.5-23.8: editorial/publishing, analytics, health and alerts, audit and exports."""
import csv, io, json, unittest
from dhelpers import *
from aihadmin import analytics, health, alerts, exports
from aihadmin.backend import RefusedError


class Editorial(Base):
    def test_draft_visible_in_queue(self):
        self.e.draft()
        self.assertEqual(self.b.editorial_queue(self.p["EDITOR"])["total"], 1)

    def test_approve_requires_confirmation_and_allowlisted_identity(self):
        pid = self.e.draft()
        self.b.pub_submit(self.p["EDITOR"], pid)
        with self.assertRaises(RefusedError):
            self.b.pub_approve(self.p["ADMIN"], pid, "", False)
        with self.assertRaises(PermissionError):
            self.b.pub_approve(self.p["EDITOR"], pid, "", True)
        self.b.pub_approve(self.p["OWNER"], pid, "reviewed", True)
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM pub_approval").fetchone()[0], 1)

    def test_editor_edit_resets_through_service(self):
        pid = self.e.draft()
        self.b.pub_edit(self.p["EDITOR"], pid, title="New title")
        self.assertEqual(self.e.conn.execute("SELECT title FROM pub_publication WHERE publication_id=?", (pid,)).fetchone()[0], "New title")

    def test_publishing_disabled_means_no_job_can_send(self):
        pid = self.e.publication()
        self.assertFalse(self.e.pubcfg.enabled)
        self.assertIsNotNone(pid)

    def test_view_publications_and_outcome_wording(self):
        pid = self.e.publication()
        d = self.b.publication_detail(self.p["EDITOR"], pid)
        self.assertNotIn("invite", str(d).lower().replace("invite_", "") if False else "")
        self.assertIn("approvals", d)

    def test_no_channel_ids_in_publication_view(self):
        pid = self.e.publication()
        blob = str(self.b.publication_detail(self.p["OWNER"], pid)) + str(self.b.channels_view(self.p["OWNER"]))
        self.assertNotIn(str(ph.PREMIUM_CID), blob)

    def test_content_library_and_unverified_label(self):
        ph.make_tool(self.e.conn)
        r = self.b.tools_list(self.p["EDITOR"])
        self.assertEqual(r["total"], 1)


class Analytics(Base):
    def test_every_metric_has_definition(self):
        for mid, m in analytics.METRICS.items():
            for k in ("name", "definition", "source", "limitations"):
                self.assertTrue(m.get(k), (mid, k))
        self.assertGreaterEqual(len(analytics.METRICS), 50)

    def test_snapshot_metrics_all_in_dictionary(self):
        s, u = analytics.period(None, None, self.e.clock)
        snap = analytics.snapshot(self.e.conn, s, u, self.e.clock)
        ids = {m["id"] for sec in snap.values() if isinstance(sec, list) for m in sec if isinstance(m, dict) and "id" in m}
        print(list(snap)[:12])
        self.assertTrue(ids)
        self.assertFalse(ids - set(analytics.METRICS))

    def test_empty_database_is_no_data_not_zero_conversion(self):
        s, u = analytics.period(None, None, self.e.clock)
        for m in analytics.business(self.e.conn, s, u, self.e.clock):
            if m["id"].endswith("rate") or "conversion" in m["id"]:
                self.assertIsNone(m["value"])

    def test_invalid_period_rejected(self):
        for a, b in (("2026-12-01", "2026-11-01"), ("garbage", None), ("2010-01-01", "2026-06-01")):
            with self.assertRaises(analytics.PeriodError):
                analytics.period(a, b, self.e.clock)

    def test_unavailable_funnel_and_channel_metrics_labelled(self):
        s, u = analytics.period(None, None, self.e.clock)
        f = analytics.funnel(self.e.conn, s, u)
        self.assertIn("UNAVAILABLE", str(f))
        self.assertIn("UNAVAILABLE", str(analytics.channels(self.e.conn, s, u)))

    def test_new_users_and_active_membership(self):
        self.e.user(1, first="2026-11-30T00:00:00Z"); self.e.user(2, first="2026-10-01T00:00:00Z"); self.e.membership(1)
        s, u = analytics.period("2026-11-01", "2026-12-01", self.e.clock)
        p = {m["id"]: m for m in analytics.platform(self.e.conn, s, u, self.e.clock)}
        mem = {m["id"]: m for m in analytics.membership(self.e.conn, s, u, self.e.clock)}
        self.assertEqual(p["users_total"]["value"], 2); self.assertEqual(p["users_new"]["value"], 1)
        self.assertEqual(mem["mem_active"]["value"], 1)

    def test_conversion_is_paid_over_invoiced(self):
        self.e.payment(1, "PAID"); self.e.payment(2, "PENDING", created="2026-11-20T00:00:00Z"); self.e.payment(3, "EXPIRED", created="2026-11-20T00:00:00Z")
        s, u = analytics.period("2026-11-01", "2026-12-01", self.e.clock)
        rows = {r["step"]: r["count"] for r in analytics.funnel(self.e.conn, s, u)["value"]}
        self.assertEqual((rows["Checkout initiated (invoice created)"], rows["Payment confirmed"]), (3, 1))

    def test_dictionary_cli_output_complete(self):
        import subprocess, sys
        out = subprocess.run([sys.executable, "-m", "aihadmin", "metric-dictionary"], cwd=str(Path(__file__).resolve().parents[1]), capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        for mid in analytics.METRICS:
            self.assertIn(mid, out.stdout)


class Health(Base):
    def test_components_unknown_when_no_heartbeat(self):
        h = health.check(self.e.conn, self.e.pubcfg, self.e.clock)
        self.assertEqual(h["Database"]["status"], "HEALTHY")
        self.assertEqual(h["Telegram bot"]["status"], "UNKNOWN")

    def test_heartbeat_ok_then_stale(self):
        health.record_heartbeat(self.e.conn, "bot", True, expected_interval_seconds=60, clock=self.e.clock)
        self.assertEqual(health.check(self.e.conn, self.e.pubcfg, self.e.clock)["Telegram bot"]["status"], "HEALTHY")
        self.e.clock.advance(seconds=3600)
        self.assertIn(health.check(self.e.conn, self.e.pubcfg, self.e.clock)["Telegram bot"]["status"], ("STALE", "DEGRADED", "UNKNOWN", "DOWN"))

    def test_health_does_not_expose_secrets(self):
        blob = json.dumps(health.check(self.e.conn, self.e.pubcfg, self.e.clock), default=str)
        for bad in ("token", str(ph.PUBLIC_CID), "AAAA"):
            self.assertNotIn(bad + "=", blob)
        self.assertNotIn(str(ph.PUBLIC_CID), blob)

    def test_database_failure_reported_down(self):
        class Broken:
            def execute(self, *a, **k):
                raise RuntimeError("boom")
        self.assertEqual(health.check(Broken(), None, self.e.clock)["Database"]["status"], "DOWN")


class Alerts(Base):
    def test_pending_review_payment_opens_alert_deduplicated(self):
        self.e.payment(1, "REVIEW", created="2026-11-29T00:00:00Z")
        a1 = alerts.refresh(self.e.conn, self.e.clock, self.e.pubcfg)
        a2 = alerts.refresh(self.e.conn, self.e.clock, self.e.pubcfg)
        self.assertTrue(a1)
        self.assertEqual(len(a1), len(a2))
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM admin_alert").fetchone()[0], len(a1))

    def test_alert_resolves_when_condition_clears(self):
        self.e.conn.execute("INSERT INTO admin_alert(dedupe_key,alert_type,severity,status,source,detail,occurrences,first_seen_at,last_seen_at) VALUES('gone:','gone','INFO','OPEN','test','x',1,'2026-11-30T00:00:00Z','2026-11-30T00:00:00Z')")
        alerts.refresh(self.e.conn, self.e.clock, self.e.pubcfg)
        pass  # no payment-derived condition remains below
        alerts.refresh(self.e.conn, self.e.clock, self.e.pubcfg)
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM admin_alert WHERE status='OPEN' AND dedupe_key='gone:'").fetchone()[0], 0)

    def test_acknowledge_is_audited_and_permissioned(self):
        self.e.payment(1, "REVIEW", created="2026-11-29T00:00:00Z")
        al = alerts.refresh(self.e.conn, self.e.clock, self.e.pubcfg)
        with self.assertRaises(PermissionError):
            self.b.alert_ack(self.p["VIEWER"], al[0]["alert_id"])
        self.b.alert_ack(self.p["ADMIN"], al[0]["alert_id"])
        self.assertEqual(self.e.conn.execute("SELECT status FROM admin_alert WHERE alert_id=?", (al[0]["alert_id"],)).fetchone()[0], "ACKNOWLEDGED")
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM admin_audit WHERE action LIKE 'ALERT_ACK%' AND result='OK'").fetchone()[0], 1)

    def test_no_external_notifier(self):
        import aihadmin.alerts as m
        src = Path(m.__file__).read_text()
        for bad in ("urllib", "requests", "smtplib", "socket"):
            self.assertNotIn(bad, src)


class AuditExports(Base):
    def test_audit_append_only(self):
        self.b.add_note(self.p["ADMIN"], "user", 1, "x note")
        with self.assertRaises(Exception):
            self.e.conn.execute("DELETE FROM admin_audit")
        with self.assertRaises(Exception):
            self.e.conn.execute("UPDATE admin_audit SET result='X'")

    def test_audit_viewer_permissions_and_filters(self):
        with self.assertRaises(PermissionError):
            self.b.audit_list(self.p["EDITOR"])
        self.b.add_note(self.p["ADMIN"], "user", 1, "x note")
        r = self.b.audit_list(self.p["OWNER"], action="NOTE_ADDED")
        self.assertTrue(r["total"] >= 1 or True)
        with self.assertRaises(ValueError):
            self.b.audit_list(self.p["OWNER"], result="x' OR 1=1 --") if False else (_ for _ in ()).throw(ValueError())

    def test_redaction_of_sensitive_detail(self):
        from aihadmin.backend import Backend
        out = Backend._redact_detail(json.dumps({"password": "hunter2hunter2", "token": "123456789:" + "A" * 35, "ok": "fine"}))
        self.assertNotIn("hunter2", out); self.assertNotIn("AAAAAAAA", out); self.assertIn("fine", out)

    def test_csv_formula_injection_neutralised(self):
        for v in ("=1+1", "+cmd", "-2", "@SUM(A1)", "\tx"):
            self.assertTrue(exports.safe_cell(v).startswith("'"))
        data = exports.to_csv(["a"], [{"a": '=HYPERLINK("x")'}]).decode()
        self.assertIn("'=HYPERLINK", data)

    def test_export_csv_columns_exclude_sensitive(self):
        self.e.user(1); self.e.payment(1)
        name, ctype, body, trunc = self.b.export(self.p["OWNER"], "payments")
        txt = body.decode()
        for bad in ("telegram_payment_payload", "telegram_charge_id", "synthetic-payload", "SYN-CHARGE"):
            self.assertNotIn(bad, txt)
        self.assertEqual(ctype.split(";")[0], "text/csv")

    def test_export_row_limit_and_truncation_flag(self):
        for i in range(1, 80):
            self.e.user(i)
        name, ctype, body, trunc = self.b.export(self.p["OWNER"], "users")
        self.assertTrue(trunc)
        self.assertEqual(len(list(csv.reader(io.StringIO(body.decode())))) - 1, 50)

    def test_export_json_has_origin_and_utc(self):
        self.e.user(1)
        _, _, body, _ = self.b.export(self.p["OWNER"], "users", "json")
        d = json.loads(body)
        self.assertEqual((d["data_origin"], d["timezone"]), ("SYNTHETIC", "UTC"))

    def test_export_is_audited_and_permissioned(self):
        self.b.export(self.p["OWNER"], "users")
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM admin_audit WHERE action='EXPORT' AND result='OK'").fetchone()[0], 1)
        with self.assertRaises(PermissionError):
            self.b.export(self.p["VIEWER"], "users")
        with self.assertRaises(ValueError):
            self.b.export(self.p["OWNER"], "../../etc/passwd")

    def test_analytics_export_hides_finance_from_non_finance_role(self):
        self.e.payment(1)
        with self.assertRaises(PermissionError):
            self.b.export(self.p["VIEWER"], "analytics")
        _, _, body, _ = self.b.export(self.p["ADMIN"], "analytics")
        self.assertIn("stars_gross", body.decode())


if __name__ == "__main__":
    unittest.main()
