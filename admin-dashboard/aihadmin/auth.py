"""Administrator authentication: scrypt password hashes, server-side sessions, CSRF tokens, login rate limiting,
and Telegram Login Widget validation (documented algorithm; never trusts a client-supplied username or id)."""
import datetime as dt, hashlib, hmac, secrets, sqlite3
from dataclasses import dataclass
from . import _deps  # noqa: F401
from . import auditlog
from .rbac import ROLES
from aihbot.timeutil import iso, parse, utcnow

MIN_PASSWORD = 12
_SCRYPT = (2 ** 14, 8, 1)
_DUMMY_HASH = None


class AuthError(Exception):
    pass


class RateLimited(AuthError):
    pass


@dataclass(frozen=True)
class Principal:
    admin_id: int
    username: str
    role: str
    telegram_user_id: object
    session_id: int
    csrf_secret: str


def hash_password(password):
    if not isinstance(password, str) or len(password) < MIN_PASSWORD:
        raise AuthError(f"password must be at least {MIN_PASSWORD} characters")
    salt = secrets.token_bytes(16)
    n, r, p = _SCRYPT
    h = hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, dklen=32)
    return f"scrypt${n}${r}${p}${salt.hex()}${h.hex()}"


def verify_password(password, stored):
    try:
        scheme, n, r, p, salt, h = stored.split("$")
        if scheme != "scrypt":
            return False
        calc = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(calc.hex(), h)
    except Exception:
        return False


def _sha(token):
    return hashlib.sha256(token.encode()).hexdigest()


def csrf_token(csrf_secret, session_id):
    return hmac.new(csrf_secret.encode(), f"csrf:{session_id}".encode(), hashlib.sha256).hexdigest()


def verify_telegram_login(data, bot_token, now=None, max_age_seconds=300):
    """Telegram Login Widget check: HMAC-SHA256 over the sorted data-check-string, keyed with SHA256(bot token), plus freshness.
    Returns the verified Telegram user id (int) or raises AuthError. The caller must still map the id to a linked, active account."""
    if not bot_token or not isinstance(data, dict) or "hash" not in data or "id" not in data or "auth_date" not in data:
        raise AuthError("invalid telegram login data")
    fields = {k: str(v) for k, v in data.items() if k != "hash"}
    check = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
    secret = hashlib.sha256(bot_token.encode()).digest()
    calc = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc, str(data["hash"])):
        raise AuthError("invalid telegram login data")
    now = now or utcnow()
    try:
        auth_date = dt.datetime.fromtimestamp(int(fields["auth_date"]), dt.timezone.utc)
        uid = int(fields["id"])
    except (ValueError, OverflowError):
        raise AuthError("invalid telegram login data")
    if abs((now - auth_date).total_seconds()) > max_age_seconds or uid <= 0:
        raise AuthError("telegram login expired")
    return uid


class AuthService:
    def __init__(self, conn, clock=utcnow, session_ttl_seconds=8 * 3600, idle_timeout_seconds=1800,
                 max_failures=5, window_seconds=900, max_ip_failures=30):
        self.c, self.clock = conn, clock
        self.ttl, self.idle, self.max_fail, self.window, self.max_ip = session_ttl_seconds, idle_timeout_seconds, max_failures, window_seconds, max_ip_failures

    # ---- accounts ----
    def _count_owners(self):
        return self.c.execute("SELECT count(*) FROM admin_account WHERE role='OWNER' AND status='ACTIVE'").fetchone()[0]

    def bootstrap_owner(self, username, telegram_user_id, password=None):
        """First OWNER only. Returns the password (generated if not supplied) so the CLI can show it ONCE; only the hash is stored."""
        if self.c.execute("SELECT count(*) FROM admin_account").fetchone()[0]:
            raise AuthError("accounts already exist: use the dashboard to add administrators")
        password = password or secrets.token_urlsafe(18)
        self._insert(username, password, "OWNER", telegram_user_id, None)
        return password

    def _insert(self, username, password, role, telegram_user_id, created_by):
        if role not in ROLES:
            raise AuthError("unknown role")
        if not isinstance(username, str) or not username.isascii() or not (3 <= len(username) <= 32) or not (username[0].isalnum() and username == username.lower()):
            raise AuthError("username must be 3-32 lowercase letters or digits (a-z, 0-9, - _ .)")
        if telegram_user_id is not None and (isinstance(telegram_user_id, bool) or not isinstance(telegram_user_id, int) or telegram_user_id <= 0):
            raise AuthError("telegram_user_id must be a positive integer")
        now = iso(self.clock())
        try:
            self.c.execute("BEGIN IMMEDIATE")
            cur = self.c.execute("INSERT INTO admin_account(username,password_hash,role,telegram_user_id,created_at,created_by) VALUES(?,?,?,?,?,?)",
                                 (username, hash_password(password), role, telegram_user_id, now, created_by))
            self.c.execute("INSERT INTO admin_role_history(admin_id,old_role,new_role,assigned_by,assigned_at,reason) VALUES(?,?,?,?,?,?)",
                           (cur.lastrowid, None, role, created_by, now, "account created"))
            self.c.execute("COMMIT")
        except sqlite3.IntegrityError:
            self.c.execute("ROLLBACK")
            raise AuthError("username or Telegram id already in use")
        except BaseException:
            if self.c.in_transaction:
                self.c.execute("ROLLBACK")
            raise
        return cur.lastrowid

    # ---- login ----
    def _recent_failures(self, col, key):
        since = iso(self.clock() - dt.timedelta(seconds=self.window))
        return self.c.execute(f"SELECT count(*) FROM admin_login_attempt WHERE {col}=? AND success=0 AND ts>=?", (key, since)).fetchone()[0]

    def _attempt(self, username_key, ip_key, ok):
        self.c.execute("INSERT INTO admin_login_attempt(ts,username_key,ip_key,success) VALUES(?,?,?,?)", (iso(self.clock()), username_key, ip_key, 1 if ok else 0))

    def login(self, username, password, ip="unknown"):
        """Returns (cookie_token, Principal). A new random token is issued on every login (no fixation: a client-supplied
        token is never adopted). Failures are counted per username and per IP and lock out after the limit."""
        global _DUMMY_HASH
        ukey = str(username or "")[:64].lower()
        ikey = str(ip or "unknown")[:64]
        if self._recent_failures("username_key", ukey) >= self.max_fail or self._recent_failures("ip_key", ikey) >= self.max_ip:
            auditlog.record(self.c, None, "LOGIN_RATE_LIMITED", "admin_account", ukey, "REFUSED", self.clock and None, self.clock)
            raise RateLimited("too many failed attempts; try again later")
        row = self.c.execute("SELECT * FROM admin_account WHERE username=?", (ukey,)).fetchone()
        if _DUMMY_HASH is None:
            _DUMMY_HASH = hash_password("dummy-password-for-timing")
        ok = verify_password(str(password or ""), row["password_hash"] if row else _DUMMY_HASH)
        if not row or not ok or row["status"] != "ACTIVE":
            self._attempt(ukey, ikey, False)
            auditlog.record(self.c, None, "LOGIN_FAILED", "admin_account", ukey, "DENIED", None, self.clock, ip=ikey)
            raise AuthError("invalid credentials")
        return self._start_session(row, ikey)

    def login_telegram(self, data, bot_token, ip="unknown"):
        ikey = str(ip or "unknown")[:64]
        if self._recent_failures("ip_key", ikey) >= self.max_ip:
            raise RateLimited("too many failed attempts; try again later")
        try:
            uid = verify_telegram_login(data, bot_token, self.clock())
        except AuthError:
            self._attempt("telegram", ikey, False)
            auditlog.record(self.c, None, "LOGIN_FAILED", "admin_account", "telegram", "DENIED", None, self.clock, ip=ikey)
            raise
        row = self.c.execute("SELECT * FROM admin_account WHERE telegram_user_id=? AND status='ACTIVE'", (uid,)).fetchone()
        if row is None:
            self._attempt("telegram", ikey, False)
            auditlog.record(self.c, None, "LOGIN_FAILED", "admin_account", "telegram:" + str(uid), "DENIED", "no linked active account", self.clock)
            raise AuthError("invalid credentials")
        return self._start_session(row, ikey)

    def _start_session(self, row, ikey):
        token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(24)
        now = self.clock()
        cur = self.c.execute("INSERT INTO admin_session(admin_id,token_hash,csrf_secret,created_at,expires_at,last_seen_at) VALUES(?,?,?,?,?,?)",
                             (row["admin_id"], _sha(token), csrf, iso(now), iso(now + dt.timedelta(seconds=self.ttl)), iso(now)))
        self.c.execute("UPDATE admin_account SET last_login_at=? WHERE admin_id=?", (iso(now), row["admin_id"]))
        self._attempt(row["username"], ikey, True)
        p = Principal(row["admin_id"], row["username"], row["role"], row["telegram_user_id"], cur.lastrowid, csrf)
        auditlog.record(self.c, p, "LOGIN", "admin_session", cur.lastrowid, "OK", None, self.clock)
        return token, p

    # ---- sessions ----
    def authenticate(self, token):
        if not token or not isinstance(token, str) or len(token) > 200:
            return None
        s = self.c.execute("SELECT s.*, a.username, a.role, a.status, a.telegram_user_id FROM admin_session s JOIN admin_account a USING(admin_id) WHERE s.token_hash=?", (_sha(token),)).fetchone()
        if s is None or s["revoked_at"] or s["status"] != "ACTIVE":
            return None
        now = self.clock()
        if parse(s["expires_at"]) <= now or (now - parse(s["last_seen_at"])).total_seconds() > self.idle:
            self.c.execute("UPDATE admin_session SET revoked_at=? WHERE session_id=? AND revoked_at IS NULL", (iso(now), s["session_id"]))
            return None
        self.c.execute("UPDATE admin_session SET last_seen_at=? WHERE session_id=?", (iso(now), s["session_id"]))
        return Principal(s["admin_id"], s["username"], s["role"], s["telegram_user_id"], s["session_id"], s["csrf_secret"])

    def logout(self, principal):
        self.c.execute("UPDATE admin_session SET revoked_at=? WHERE session_id=? AND revoked_at IS NULL", (iso(self.clock()), principal.session_id))
        auditlog.record(self.c, principal, "LOGOUT", "admin_session", principal.session_id, "OK", None, self.clock)

    def revoke_all(self, admin_id):
        self.c.execute("UPDATE admin_session SET revoked_at=? WHERE admin_id=? AND revoked_at IS NULL", (iso(self.clock()), admin_id))

    def check_csrf(self, principal, supplied):
        return bool(supplied) and hmac.compare_digest(csrf_token(principal.csrf_secret, principal.session_id), str(supplied))
