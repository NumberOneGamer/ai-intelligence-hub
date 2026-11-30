"""Brief 23.1: authentication."""
import hashlib, hmac, time, unittest
from dhelpers import *
from aihadmin.auth import AuthError, RateLimited, verify_password, hash_password, verify_telegram_login, csrf_token


class Auth(Base):
    def test_valid_login_and_session(self):
        tok, p = self.e.auth.login("owner", PW, "9.9.9.9")
        self.assertEqual(p.role, "OWNER")
        self.assertEqual(self.e.auth.authenticate(tok).admin_id, p.admin_id)

    def test_invalid_password_and_unknown_user_same_error(self):
        for u in ("owner", "nobody"):
            with self.assertRaises(AuthError) as cm:
                self.e.auth.login(u, "wrong password here", "2.2.2.2")
            self.assertEqual(str(cm.exception), "invalid credentials")

    def test_password_stored_hashed_not_plain(self):
        stored = self.e.conn.execute("SELECT password_hash FROM admin_account WHERE username='owner'").fetchone()[0]
        self.assertTrue(stored.startswith("scrypt$"))
        self.assertNotIn(PW, stored)
        self.assertTrue(verify_password(PW, stored))
        self.assertFalse(verify_password("x" * 20, stored))

    def test_short_password_refused(self):
        with self.assertRaises(AuthError):
            hash_password("short")

    def test_session_token_stored_only_as_hash(self):
        tok, _ = self.e.auth.login("owner", PW)
        rows = self.e.conn.execute("SELECT token_hash FROM admin_session").fetchall()
        self.assertTrue(all(tok not in r[0] for r in rows))
        self.assertEqual(self.e.conn.execute("SELECT count(*) FROM admin_session WHERE token_hash=?", (tok,)).fetchone()[0], 0)

    def test_session_absolute_expiry(self):
        tok, _ = self.e.auth.login("owner", PW)
        self.e.clock.advance(seconds=self.e.cfg.session_ttl_seconds + 1)
        self.assertIsNone(self.e.auth.authenticate(tok))

    def test_session_idle_expiry(self):
        tok, _ = self.e.auth.login("owner", PW)
        self.e.clock.advance(seconds=self.e.cfg.idle_timeout_seconds + 5)
        self.assertIsNone(self.e.auth.authenticate(tok))

    def test_activity_extends_idle_window(self):
        tok, _ = self.e.auth.login("owner", PW)
        for _ in range(3):
            self.e.clock.advance(seconds=self.e.cfg.idle_timeout_seconds - 60)
            self.assertIsNotNone(self.e.auth.authenticate(tok))

    def test_logout_revokes(self):
        tok, p = self.e.auth.login("owner", PW)
        self.e.auth.logout(p)
        self.assertIsNone(self.e.auth.authenticate(tok))

    def test_revoked_session_rejected(self):
        tok, p = self.e.auth.login("owner", PW)
        self.e.auth.revoke_all(p.admin_id)
        self.assertIsNone(self.e.auth.authenticate(tok))

    def test_fixation_new_token_each_login_and_client_token_not_adopted(self):
        t1, _ = self.e.auth.login("owner", PW)
        t2, _ = self.e.auth.login("owner", PW)
        self.assertNotEqual(t1, t2)
        self.assertIsNone(self.e.auth.authenticate("attacker-chosen-token"))

    def test_disabled_account_cannot_login_or_use_session(self):
        tok, p = self.e.auth.login("admin1", PW)
        self.e.conn.execute("UPDATE admin_account SET status='DISABLED' WHERE username='admin1'")
        self.assertIsNone(self.e.auth.authenticate(tok))
        with self.assertRaises(AuthError):
            self.e.auth.login("admin1", PW)

    def test_rate_limit_locks_after_failures(self):
        for _ in range(5):
            with self.assertRaises(AuthError):
                self.e.auth.login("owner", "bad password value", "3.3.3.3")
        with self.assertRaises(RateLimited):
            self.e.auth.login("owner", PW, "4.4.4.4")      # correct password but locked by username

    def test_rate_limit_window_expires(self):
        for _ in range(5):
            with self.assertRaises(AuthError):
                self.e.auth.login("owner", "bad password value", "3.3.3.3")
        self.e.clock.advance(seconds=self.e.cfg.login_window_seconds + 1)
        self.assertEqual(self.e.auth.login("owner", PW)[1].role, "OWNER")

    def test_ip_rate_limit(self):
        a = AuthService(self.e.conn, self.e.clock, max_failures=100, max_ip_failures=3)
        for i in range(3):
            with self.assertRaises(AuthError):
                a.login(f"user{i}", "bad password value", "5.5.5.5")
        with self.assertRaises(RateLimited):
            a.login("owner", PW, "5.5.5.5")

    def test_auth_events_audited(self):
        with self.assertRaises(AuthError):
            self.e.auth.login("owner", "bad password value")
        acts = [r[0] for r in self.e.conn.execute("SELECT action FROM admin_audit")]
        self.assertIn("LOGIN", acts); self.assertIn("LOGIN_FAILED", acts)

    def test_audit_never_contains_password(self):
        with self.assertRaises(AuthError):
            self.e.auth.login("owner", "my-secret-attempt-123")
        blob = " ".join(str(tuple(r)) for r in self.e.conn.execute("SELECT * FROM admin_audit"))
        self.assertNotIn("my-secret-attempt-123", blob)

    def test_csrf_token_bound_to_session(self):
        p = self.p["OWNER"]
        self.assertTrue(self.e.auth.check_csrf(p, csrf_token(p.csrf_secret, p.session_id)))
        self.assertFalse(self.e.auth.check_csrf(p, "forged"))
        self.assertFalse(self.e.auth.check_csrf(p, ""))
        other = self.p["ADMIN"]
        self.assertFalse(self.e.auth.check_csrf(p, csrf_token(other.csrf_secret, other.session_id)))

    def test_only_first_owner_bootstrap(self):
        with self.assertRaises(AuthError):
            self.e.auth.bootstrap_owner("second", 1234)


class TelegramLogin(Base):
    TOKEN = "123456789:" + "A" * 35

    def _data(self, uid=9001, age=10, token=None, tamper=False):
        d = {"id": str(uid), "first_name": "T", "auth_date": str(int(self.e.clock().timestamp()) - age)}
        check = "\n".join(f"{k}={d[k]}" for k in sorted(d))
        d["hash"] = hmac.new(hashlib.sha256((token or self.TOKEN).encode()).digest(), check.encode(), hashlib.sha256).hexdigest()
        if tamper:
            d["id"] = "1"
        return d

    def test_valid(self):
        self.assertEqual(verify_telegram_login(self._data(), self.TOKEN, self.e.clock()), 9001)

    def test_wrong_token_tampered_and_stale_rejected(self):
        for d in (self._data(token="1:" + "B" * 35), self._data(tamper=True), self._data(age=4000)):
            with self.assertRaises(AuthError):
                verify_telegram_login(d, self.TOKEN, self.e.clock())

    def test_login_requires_linked_active_account(self):
        tok, p = self.e.auth.login_telegram(self._data(9001), self.TOKEN)
        self.assertEqual(p.role, "OWNER")
        with self.assertRaises(AuthError):
            self.e.auth.login_telegram(self._data(777), self.TOKEN)      # valid signature, unlinked id

    def test_client_supplied_username_ignored(self):
        d = self._data(777)
        d["username"] = "owner"
        with self.assertRaises(AuthError):
            self.e.auth.login_telegram(d, self.TOKEN)


if __name__ == "__main__":
    unittest.main()
