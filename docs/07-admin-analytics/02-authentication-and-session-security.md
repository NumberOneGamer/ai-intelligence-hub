# 02 Authentication and session security

- Accounts live in `admin_account`. Passwords: scrypt with a per-password salt, minimum length 12, stored only as `scrypt$...` hashes.
- First owner is created by `python -m aihadmin create-owner --username U --telegram-id ID`. The password is generated and shown once. Only one bootstrap is allowed; later accounts are created by an OWNER in the dashboard.
- Login returns one generic error for unknown user and wrong password.
- Rate limit: 5 failures per username and per IP inside 900 s (configurable) locks further attempts, including with the right password.
- Sessions: server-side rows in `admin_session`; the cookie holds a random token, the database stores only its SHA-256. Absolute TTL 8 h, idle timeout 30 min, logout and role change revoke. A new token is issued on every login, a client-supplied token is never adopted (fixation).
- Cookie: HttpOnly, SameSite=Strict, Secure (default on; off only for local http testing).
- CSRF: per-session HMAC token on every POST, checked before routing. Failures are audited as CSRF_REJECTED.
- Telegram Login Widget (optional, `AIHADM_TELEGRAM_LOGIN=true`): HMAC check with the bot token, 1 h freshness, and the Telegram id must already be linked to an ACTIVE dashboard account. Verified by synthetic hash tests only: NOT VERIFIED against real Telegram.
- Headers on every response: CSP `default-src 'none'`, X-Frame-Options DENY, nosniff, no-referrer, Cache-Control no-store.
- Login form carries a signed, expiring form token.
- Not implemented: MFA, password reset by email, IP allowlisting. Document as deferred (doc 18).

Tests: `tests/test_auth.py` (23), `tests/test_web_security_perf.py` (25). Data origin: every test uses SYNTHETIC rows inserted by SQL into in-memory databases. No real user, payment or channel data exists in this repository.
