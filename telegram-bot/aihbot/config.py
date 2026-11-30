"""Configuration from environment variables only. The token is never hardcoded, never logged, never in repr."""
import os, re
from dataclasses import dataclass, field
from pathlib import Path
from ._engine import REPO_ROOT

TOKEN_RE = re.compile(r"^\d{5,}:[A-Za-z0-9_-]{30,}$")
_TOKEN_ANYWHERE = re.compile(r"(?:bot)?\d{5,}:[A-Za-z0-9_-]{30,}")
DEFAULT_DB = str(REPO_ROOT / "research-engine" / "research-data" / "research.db")


class ConfigError(Exception):
    pass


def redact(text, token=None):
    """Remove the bot token (and anything shaped like one) from text before it is logged or shown."""
    s = str(text)
    if token:
        s = s.replace(token, "[REDACTED]")
    return _TOKEN_ANYWHERE.sub("[REDACTED]", s)


@dataclass(frozen=True)
class Config:
    token: str = field(default="", repr=False)
    db_path: str = DEFAULT_DB
    support_contact: str = ""
    env: str = "production"
    log_level: str = "INFO"
    poll_timeout: int = 30
    page_size: int = 5
    dev_premium_user_ids: frozenset = frozenset()

    @classmethod
    def from_env(cls, environ=None):
        e = os.environ if environ is None else environ
        env = e.get("AIH_ENV", "production").strip().lower()
        if env not in ("production", "development"):
            raise ConfigError("AIH_ENV must be 'production' or 'development'")
        ids = set()
        raw = e.get("AIH_DEV_PREMIUM_USER_IDS", "").strip()
        if raw:
            if env != "development":
                raise ConfigError("AIH_DEV_PREMIUM_USER_IDS is a development-only test fixture; refused when AIH_ENV is not 'development'")
            for part in raw.split(","):
                part = part.strip()
                if not part.isdigit() or int(part) <= 0:
                    raise ConfigError("AIH_DEV_PREMIUM_USER_IDS must be comma separated positive integers")
                ids.add(int(part))
        try:
            timeout = int(e.get("AIH_POLL_TIMEOUT", "30"))
        except ValueError:
            raise ConfigError("AIH_POLL_TIMEOUT must be an integer")
        if not 1 <= timeout <= 50:
            raise ConfigError("AIH_POLL_TIMEOUT must be between 1 and 50")
        level = e.get("AIH_LOG_LEVEL", "INFO").upper()
        if level not in ("DEBUG", "INFO", "WARNING", "ERROR"):
            raise ConfigError("AIH_LOG_LEVEL invalid")
        return cls(token=e.get("AIH_BOT_TOKEN", "").strip(), db_path=e.get("AIH_DB", DEFAULT_DB),
                   support_contact=e.get("AIH_SUPPORT_CONTACT", "").strip()[:200], env=env, log_level=level,
                   poll_timeout=timeout, dev_premium_user_ids=frozenset(ids))

    def require_token(self):
        if not self.token:
            raise ConfigError("AIH_BOT_TOKEN is not set")
        if not TOKEN_RE.match(self.token):
            raise ConfigError("AIH_BOT_TOKEN does not look like a Telegram bot token")
        return self.token
