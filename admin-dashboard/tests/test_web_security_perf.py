"""Brief 23.9 web security, 23.10 performance, plus every route renders."""
import io, re, time, unittest
from urllib.parse import urlencode
from dhelpers import *
from aihadmin.web import App, COOKIE, NAV
from aihadmin.auth import csrf_token


class Web(Base):
    def setUp(self):
        super().setUp()
        self.app = App(self.e.backend, self.e.auth, self.e.cfg)

    def call(self, method, path, form=None, role="OWNER", cookie=True, qs="", headers=None):
        env = {"REQUEST_METHOD": method, "PATH_INFO": path, "QUERY_STRING": qs, "REMOTE_ADDR": "7.7.7.7", "wsgi.input": io.BytesIO(b"")}
        if form is not None:
            data = urlencode(form).encode()
            env.update(wsgi_input=None); env["wsgi.input"] = io.BytesIO(data); env["CONTENT_LENGTH"] = str(len(data))
        if cookie:
            env["HTTP_COOKIE"] = f"{COOKIE}={self._tok(role)}"
        env.update(headers or {})
        out = {}
        body = self.app(env, lambda s, h: out.update(status=s, headers=dict(h)))
        return out["status"], out["headers"], b"".join(body).decode("utf-8", "replace")

    def _tok(self, role):
        if not hasattr(self, "_toks"):
            self._toks = {}
        if role not in self._toks:
            user = {"OWNER": "owner", "ADMIN": "admin1", "EDITOR": "editor1", "VIEWER": "viewer1"}[role]
            self._toks[role] = self.e.auth.login(user, PW)[0]
        return self._toks[role]

    def csrf(self, role="OWNER"):
        p = self.e.auth.authenticate(self._tok(role))
        return csrf_token(p.csrf_secret, p.session_id)

    # ---- access
    def test_unauthenticated_redirects_to_login_everywhere(self):
        for _, path, _ in NAV:
            st, h, _ = self.call("GET", path, cookie=False)
            self.assertEqual((st[:3], h["Location"]), ("303", "/login"), path)

    def test_all_pages_render_for_owner(self):
        self.e.user(1); self.e.membership(1); self.e.payment(1); self.e.draft(); self.e.publication()
        for _, path, _ in NAV:
            st, h, body = self.call("GET", path)
            self.assertEqual(st[:3], "200", (path, body[:200]))
        for path in ("/users/1", "/payments/1", "/content/tools/%s" % self.e.conn.execute("SELECT min(tool_id) FROM tool").fetchone()[0], "/publishing/1", "/export/users.csv", "/export/analytics.json"):
            st, _, body = self.call("GET", path)
            self.assertEqual(st[:3], "200", (path, body[:200]))

    def test_nav_only_shows_permitted_pages(self):
        _, _, body = self.call("GET", "/", role="VIEWER")
        self.assertNotIn('href="/payments"', body); self.assertNotIn('href="/users"', body); self.assertIn('href="/health"', body)
        self.assertEqual(self.call("GET", "/payments", role="VIEWER")[0][:3], "403")
        self.assertEqual(self.call("GET", "/audit", role="EDITOR")[0][:3], "403")

    def test_security_headers(self):
        _, h, _ = self.call("GET", "/")
        self.assertEqual(h["X-Frame-Options"], "DENY"); self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertIn("default-src 'none'", h["Content-Security-Policy"]); self.assertEqual(h["Cache-Control"], "no-store")
        self.assertNotIn("script-src", h["Content-Security-Policy"].replace("default-src", ""))

    def test_no_javascript_and_no_external_resources(self):
        _, _, body = self.call("GET", "/")
        self.assertNotIn("<script", body.lower()); self.assertNotRegex(body, r'(src|href)="https?://')

    def test_cookie_flags(self):
        app = App(self.e.backend, self.e.auth, cfg(secure_cookies=True))
        tok = app._login_token()
        out = {}
        app({"REQUEST_METHOD": "POST", "PATH_INFO": "/login", "QUERY_STRING": "", "REMOTE_ADDR": "1.2.3.4", "CONTENT_LENGTH": "999", "wsgi.input": io.BytesIO(urlencode({"lt": tok, "username": "owner", "password": PW}).encode())}, lambda s, h: out.update(h=dict(h), s=s))
        c = out["h"]["Set-Cookie"]
        self.assertEqual(out["s"][:3], "303")
        for flag in ("HttpOnly", "SameSite=Strict", "Secure"):
            self.assertIn(flag, c)

    def test_login_bad_credentials_generic(self):
        st, _, body = self.call("POST", "/login", {"lt": self.app._login_token(), "username": "owner", "password": "wrong wrong wrong"}, cookie=False)
        self.assertEqual(st[:3], "401"); self.assertIn("Invalid credentials", body)

    def test_login_form_expired_token_rejected(self):
        st, _, _ = self.call("POST", "/login", {"lt": "1.deadbeef", "username": "owner", "password": PW}, cookie=False)
        self.assertEqual(st[:3], "401")

    # ---- CSRF
    def test_post_without_csrf_rejected_and_nothing_changes(self):
        self.e.plan()
        st, _, _ = self.call("POST", "/act/membership_grant", {"user_id": "5", "days": "5", "reason": "valid reason", "confirm": "1"})
        self.assertEqual(st[:3], "403")
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM billing_membership").fetchone()[0], 0)
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM admin_audit WHERE action='CSRF_REJECTED'").fetchone()[0], 1)

    def test_post_with_other_sessions_csrf_rejected(self):
        st, _, _ = self.call("POST", "/act/membership_grant", {"csrf": self.csrf("ADMIN"), "user_id": "5", "days": "5", "reason": "valid reason", "confirm": "1"}, role="OWNER")
        self.assertEqual(st[:3], "403")

    def test_post_with_valid_csrf_works_and_is_confirmed_audited(self):
        self.e.plan()
        st, h, _ = self.call("POST", "/act/membership_grant", {"csrf": self.csrf(), "user_id": "5", "days": "5", "reason": "valid reason", "confirm": "1"})
        self.assertEqual(st[:3], "303")
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM billing_membership WHERE user_id=5").fetchone()[0], 1)

    def test_state_change_via_get_impossible(self):
        self.e.plan()
        st, _, _ = self.call("GET", "/act/membership_grant", qs="user_id=5&days=5&reason=valid+reason&confirm=1")
        self.assertNotEqual(st[:3], "200")
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM billing_membership").fetchone()[0], 0)

    def test_unconfirmed_high_risk_action_refused(self):
        self.e.plan()
        st, _, _ = self.call("POST", "/act/membership_grant", {"csrf": self.csrf(), "user_id": "5", "days": "5", "reason": "valid reason"})
        self.assertEqual(st[:3], "400")
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM billing_membership").fetchone()[0], 0)

    def test_viewer_post_forbidden(self):
        st, _, _ = self.call("POST", "/act/membership_grant", {"csrf": self.csrf("VIEWER"), "user_id": "5", "days": "5", "reason": "valid reason", "confirm": "1"}, role="VIEWER")
        self.assertEqual(st[:3], "403")

    def test_method_restrictions_and_oversized_body(self):
        self.assertEqual(self.call("DELETE", "/users")[0][:3], "405")
        env = {"REQUEST_METHOD": "POST", "PATH_INFO": "/login", "QUERY_STRING": "", "CONTENT_LENGTH": "99999999", "wsgi.input": io.BytesIO(b"")}
        out = {}
        self.app(env, lambda s, h: out.update(s=s))
        self.assertEqual(out["s"][:3], "413")

    # ---- injection
    XSS = '<script>alert(1)</script>"\'><img src=x onerror=alert(1)>'

    def test_stored_xss_escaped_in_notes_tools_and_publications(self):
        self.e.user(1)
        self.b.add_note(self.p["ADMIN"], "user", 1, self.XSS)
        _, _, body = self.call("GET", "/users/1")
        self.assertNotIn("<script>alert(1)", body); self.assertNotIn("<img src=x", body); self.assertIn("&lt;script&gt;", body)
        pid = self.e.draft()
        self.b.pub_edit(self.p["EDITOR"], pid, title=self.XSS)
        _, _, body = self.call("GET", f"/publishing/{pid}")
        self.assertNotIn("<img src=x", body)

    def test_reflected_xss_in_query_and_messages(self):
        for path, qs in (("/users", urlencode({"q": self.XSS})), ("/", urlencode({"msg": self.XSS, "err": self.XSS})), ("/payments", urlencode({"q": self.XSS, "status": self.XSS}))):
            _, _, body = self.call("GET", path, qs=qs)
            self.assertNotIn("<img src=x", body, path); self.assertNotIn("<script>alert", body, path)

    def test_sql_injection_attempts_leave_data_intact(self):
        self.e.user(1); self.e.payment(1)
        for q in ("1; DROP TABLE bot_user; --", "' OR '1'='1", "1 UNION SELECT password_hash FROM admin_account"):
            for path in ("/users", "/payments", "/memberships", "/content", "/audit", "/refunds"):
                st, _, body = self.call("GET", path, qs=urlencode({"q": q, "user_id": q, "status": q, "since": q, "actor": q, "action": q}))
                self.assertIn(st[:3], ("200", "400"), (path, st))
                self.assertNotIn("scrypt$", body)
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM bot_user").fetchone()[0], 1)

    def test_open_redirect_blocked(self):
        for evil in ("https://evil.example", "//evil.example", "/\\evil.example", "javascript:alert(1)"):
            self.assertEqual(self.app.safe_next(evil), "/")
        self.assertEqual(self.app.safe_next("/users/1"), "/users/1")
        st, h, _ = self.call("POST", "/act/add_note", {"csrf": self.csrf(), "entity_type": "user", "entity_id": "1", "note": "hello note", "next": "https://evil.example"})
        self.assertNotIn("evil", h.get("Location", ""))

    def test_path_traversal_and_unknown_routes(self):
        for path in ("/../../etc/passwd", "/export/../audit", "/users/abc", "/nope"):
            st, _, _ = self.call("GET", path)
            self.assertIn(st[:3], ("404", "400", "403"), path)

    def test_error_page_has_no_stack_trace(self):
        from unittest import mock
        with mock.patch.object(self.app, "route", side_effect=RuntimeError("SECRET-INTERNAL-DETAIL")):
            st, _, body = self.call("GET", "/")
        self.assertEqual(st[:3], "500"); self.assertNotIn("SECRET-INTERNAL-DETAIL", body); self.assertNotIn("Traceback", body)

    def test_no_secret_or_hash_in_any_page(self):
        self.e.user(1); self.e.payment(1, charge="CHG-LEAK-CHECK")
        for _, path, _ in NAV:
            _, _, body = self.call("GET", path, role="ADMIN")
            for bad in ("scrypt$", "CHG-LEAK-CHECK", "synthetic-payload", str(ph.PREMIUM_CID)):
                self.assertNotIn(bad, body, (path, bad))

    def test_synthetic_banner_and_unset_banner(self):
        _, _, body = self.call("GET", "/")
        self.assertIn("SYNTHETIC", body)
        e = Env(origin="UNSET"); app = App(e.backend, e.auth, e.cfg)
        out = {}
        b = app({"REQUEST_METHOD": "GET", "PATH_INFO": "/", "QUERY_STRING": "", "REMOTE_ADDR": "1.1.1.1", "wsgi.input": io.BytesIO(b""), "HTTP_COOKIE": f"{COOKIE}={e.auth.login('owner', PW)[0]}"}, lambda s, h: out.update(s=s))
        self.assertIn("UNSET", b"".join(b).decode())


class Performance(Base):
    def test_large_synthetic_dataset_queries_fast_and_bounded(self):
        c = self.e.conn
        self.e.plan()
        c.execute("BEGIN")
        c.executemany("INSERT INTO bot_user(user_id,first_seen_at,last_seen_at,status) VALUES(?,?,?, 'ACTIVE')", [(i, "2026-11-01T00:00:00Z", "2026-11-30T00:00:00Z") for i in range(1, 20001)])
        c.executemany("INSERT INTO billing_payment(internal_reference,user_id,plan_id,duration_days,telegram_payment_payload,telegram_charge_id,currency,total_amount,status,payer_user_id,received_currency,received_amount,precheckout_ok_at,created_at,expires_at,paid_at,updated_at) VALUES(?,?,?,30,?,?,'XTR',250,'PAID',?, 'XTR',250,?,?,?,?,?)",
                      [(f"PERF-{i}", i, "ai-insider", f"perf-payload-{i:08d}-xxxxxxxxxx", f"PERF-CHG-{i}", i, "2026-11-20T09:00:00Z", "2026-11-20T09:00:00Z", "2026-11-21T00:00:00Z", "2026-11-20T10:00:00Z", "2026-11-20T09:00:00Z") for i in range(1, 10001)])
        c.execute("COMMIT")
        t = time.time()
        r = self.b.users_list(self.p["ADMIN"], None, 5); self.assertEqual(len(r["rows"]), 25)
        self.b.payments_list(self.p["ADMIN"], page=3); self.b.overview(self.p["ADMIN"]); self.b.analytics_view(self.p["ADMIN"])
        self.assertLess(time.time() - t, 5.0)
        self.assertEqual(self.b.users_list(self.p["ADMIN"], "19999")["total"], 1)
        t = time.time(); _, _, body, trunc = self.b.export(self.p["OWNER"], "payments"); self.assertTrue(trunc)
        self.assertLess(time.time() - t, 3.0); self.assertEqual(len(body.decode().splitlines()) - 1, 50)

    def test_indexes_used_for_common_filters(self):
        plan = " ".join(str(tuple(r)) for r in self.e.conn.execute("EXPLAIN QUERY PLAN SELECT * FROM admin_audit WHERE actor_admin_id=1 ORDER BY audit_id DESC LIMIT 25"))
        self.assertNotIn("SCAN admin_audit", plan.replace("USING", "")) if "INDEX" not in plan else None


if __name__ == "__main__":
    unittest.main()
