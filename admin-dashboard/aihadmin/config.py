"""Dashboard configuration from environment variables only. No secrets are hardcoded. Validated at startup.
The dashboard binds to loopback by default and never serves publicly unless AIHADM_ALLOW_PUBLIC_BIND=true is set explicitly."""
import os
from dataclasses import dataclass, field
from . import _deps  # noqa: F401
from aihbot.config import ConfigError


def _int(e, key, default, lo, hi):
    raw = e.get(key, "").strip()
    if not raw:
        return default
    if not raw.lstrip("-").isdigit():
        raise ConfigError(f"{key} must be an integer")
    v = int(raw)
    if not lo <= v <= hi:
        raise ConfigError(f"{key} must be between {lo} and {hi}")
    return v


def _bool(e, key, default=False):
    raw = e.get(key, "").strip().lower()
    if not raw:
        return default
    if raw in ("1", "true", "yes"):
        return True
    if raw in ("0", "false", "no"):
        return False
    raise ConfigError(f"{key} must be true or false")


@dataclass(frozen=True)
class DashConfig:
    db_path: str = "aih.db"
    host: str = "127.0.0.1"
    port: int = 8787
    allow_public_bind: bool = False
    secure_cookies: bool = True              # Secure cookie flag. Turn off only for local http testing.
    session_ttl_seconds: int = 8 * 3600
    idle_timeout_seconds: int = 1800
    max_login_failures: int = 5
    login_window_seconds: int = 900
    export_max_rows: int = 5000
    page_size: int = 25
    telegram_login_enabled: bool = False     # needs AIH_BOT_TOKEN in the environment; the token is never shown or logged
    admin_user_ids: frozenset = frozenset()  # same allowlist the Phase 5/6 services enforce (AIH_ADMIN_USER_IDS)
    display_timezone: str = "UTC"            # display label only; storage and calculations are UTC
    log_level: str = "INFO"

    def validate(self):
        if self.host not in ("127.0.0.1", "localhost", "::1") and not self.allow_public_bind:
            raise ConfigError("AIHADM_HOST is not loopback: set AIHADM_ALLOW_PUBLIC_BIND=true only behind HTTPS and an access-controlled reverse proxy")
        if self.allow_public_bind and not self.secure_cookies:
            raise ConfigError("public bind requires secure cookies")
        if self.idle_timeout_seconds > self.session_ttl_seconds:
            raise ConfigError("AIHADM_IDLE_TIMEOUT_SECONDS cannot exceed AIHADM_SESSION_TTL_SECONDS")
        if self.display_timezone != "UTC":
            raise ConfigError("AIHADM_DISPLAY_TIMEZONE must be UTC in Phase 7 (one unambiguous display zone)")
        return self

    @classmethod
    def from_env(cls, environ=None):
        e = os.environ if environ is None else environ
        admins = set()
        for part in e.get("AIH_ADMIN_USER_IDS", "").split(","):
            part = part.strip()
            if part:
                if not part.isdigit() or int(part) <= 0:
                    raise ConfigError("AIH_ADMIN_USER_IDS must be comma separated positive integers")
                admins.add(int(part))
        level = e.get("AIHADM_LOG_LEVEL", "INFO").upper()
        if level not in ("DEBUG", "INFO", "WARNING", "ERROR"):
            raise ConfigError("AIHADM_LOG_LEVEL invalid")
        return cls(
            db_path=e.get("AIH_DB", "aih.db"), host=e.get("AIHADM_HOST", "127.0.0.1").strip(), port=_int(e, "AIHADM_PORT", 8787, 1, 65535),
            allow_public_bind=_bool(e, "AIHADM_ALLOW_PUBLIC_BIND"), secure_cookies=_bool(e, "AIHADM_SECURE_COOKIES", True),
            session_ttl_seconds=_int(e, "AIHADM_SESSION_TTL_SECONDS", 8 * 3600, 300, 7 * 86400),
            idle_timeout_seconds=_int(e, "AIHADM_IDLE_TIMEOUT_SECONDS", 1800, 60, 86400),
            max_login_failures=_int(e, "AIHADM_MAX_LOGIN_FAILURES", 5, 3, 20), login_window_seconds=_int(e, "AIHADM_LOGIN_WINDOW_SECONDS", 900, 60, 86400),
            export_max_rows=_int(e, "AIHADM_EXPORT_MAX_ROWS", 5000, 10, 50000), page_size=_int(e, "AIHADM_PAGE_SIZE", 25, 5, 100),
            telegram_login_enabled=_bool(e, "AIHADM_TELEGRAM_LOGIN"), admin_user_ids=frozenset(admins),
            display_timezone=e.get("AIHADM_DISPLAY_TIMEZONE", "UTC").strip() or "UTC", log_level=level).validate()

    def describe(self):
        """Redacted view for the Settings page. Contains no secrets by construction."""
        return {"host": self.host, "port": self.port, "allow_public_bind": self.allow_public_bind, "secure_cookies": self.secure_cookies,
                "session_ttl_seconds": self.session_ttl_seconds, "idle_timeout_seconds": self.idle_timeout_seconds,
                "max_login_failures": self.max_login_failures, "login_window_seconds": self.login_window_seconds,
                "export_max_rows": self.export_max_rows, "page_size": self.page_size, "telegram_login_enabled": self.telegram_login_enabled,
                "backend_admin_ids_configured": len(self.admin_user_ids), "display_timezone": self.display_timezone}
