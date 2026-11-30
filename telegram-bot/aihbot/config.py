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
class PremiumConfig:
    """Phase 5 paid membership settings. Present only when the owner has configured a price. Nothing here has a default price."""
    channel_id: str
    plan_id: str = "ai-insider"
    plan_name: str = "AI Insider"
    plan_description: str = "Private premium channel: curated AI discoveries, detailed reviews and workflow tutorials."
    stars_price: int = 0
    duration_days: int = 30
    invoice_ttl_minutes: int = 60
    invite_ttl_minutes: int = 60
    expiry_warning_days: int = 3
    maintenance_interval_seconds: int = 60
    refund_processing_enabled: bool = False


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


def _bool(e, key):
    raw = e.get(key, "").strip().lower()
    if raw in ("", "0", "false", "no"):
        return False
    if raw in ("1", "true", "yes"):
        return True
    raise ConfigError(f"{key} must be true or false")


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
    premium: object = None                       # PremiumConfig or None (payments disabled)
    admin_user_ids: frozenset = frozenset()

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
        admins = set()
        for part in e.get("AIH_ADMIN_USER_IDS", "").split(","):
            part = part.strip()
            if not part:
                continue
            if not part.isdigit() or int(part) <= 0:
                raise ConfigError("AIH_ADMIN_USER_IDS must be comma separated positive integers")
            admins.add(int(part))
        support = e.get("AIH_SUPPORT_CONTACT", "").strip()[:200]
        premium = cls._premium_from_env(e, support, ids, admins)
        return cls(token=e.get("AIH_BOT_TOKEN", "").strip(), db_path=e.get("AIH_DB", DEFAULT_DB),
                   support_contact=support, env=env, log_level=level,
                   poll_timeout=timeout, dev_premium_user_ids=frozenset(ids), premium=premium, admin_user_ids=frozenset(admins))

    @staticmethod
    def _premium_from_env(e, support, dev_ids, admins):
        """Payments are enabled only when AIH_PREMIUM_STARS_PRICE is set. A half-configured setup is an error, never a silent default."""
        price_raw = e.get("AIH_PREMIUM_STARS_PRICE", "").strip()
        others = [k for k in ("AIH_PREMIUM_CHANNEL_ID", "AIH_PREMIUM_PLAN_ID", "AIH_PREMIUM_DURATION_DAYS") if e.get(k, "").strip()]
        if not price_raw:
            if others:
                raise ConfigError("premium settings are present but AIH_PREMIUM_STARS_PRICE is not set: refusing a half-configured payment setup")
            return None
        if dev_ids:
            raise ConfigError("AIH_DEV_PREMIUM_USER_IDS cannot be combined with real payments")
        channel = e.get("AIH_PREMIUM_CHANNEL_ID", "").strip()
        if not re.fullmatch(r"-100\d{5,15}", channel):
            raise ConfigError("AIH_PREMIUM_CHANNEL_ID must be a numeric channel id like -1001234567890 (private channel, no public username)")
        plan_id = e.get("AIH_PREMIUM_PLAN_ID", "ai-insider").strip()
        if not re.fullmatch(r"[a-z0-9][a-z0-9\-]{0,39}", plan_id):
            raise ConfigError("AIH_PREMIUM_PLAN_ID must be lowercase letters, digits and dashes")
        name = e.get("AIH_PREMIUM_PLAN_NAME", "AI Insider").strip()
        if not 1 <= len(name) <= 32:
            raise ConfigError("AIH_PREMIUM_PLAN_NAME must be 1-32 characters (Telegram invoice title limit)")
        if not support:
            raise ConfigError("AIH_SUPPORT_CONTACT is required when payments are enabled (Telegram requires a payment support contact)")
        if not admins:
            raise ConfigError("AIH_ADMIN_USER_IDS is required when payments are enabled")
        defaults = PremiumConfig(channel_id=channel)
        desc = e.get("AIH_PREMIUM_PLAN_DESCRIPTION", defaults.plan_description).strip()
        if not 1 <= len(desc) <= 255:
            raise ConfigError("AIH_PREMIUM_PLAN_DESCRIPTION must be 1-255 characters")
        return PremiumConfig(
            channel_id=channel, plan_id=plan_id, plan_name=name, plan_description=desc,
            stars_price=_int(e, "AIH_PREMIUM_STARS_PRICE", 0, 1, 100000),
            duration_days=_int(e, "AIH_PREMIUM_DURATION_DAYS", 30, 1, 366),
            invoice_ttl_minutes=_int(e, "AIH_INVOICE_TTL_MINUTES", 60, 5, 1440),
            invite_ttl_minutes=_int(e, "AIH_INVITE_TTL_MINUTES", 60, 5, 10080),
            expiry_warning_days=_int(e, "AIH_EXPIRY_WARNING_DAYS", 3, 1, 30),
            maintenance_interval_seconds=_int(e, "AIH_MAINTENANCE_INTERVAL_SECONDS", 60, 10, 3600),
            refund_processing_enabled=_bool(e, "AIH_REFUND_PROCESSING_ENABLED"))

    def require_token(self):
        if self.premium is not None:
            raise ConfigError("Phase 5 live integration is blocked pending owner acceptance and policy decisions; clear premium settings to run the Phase 4 bot")
        if not self.token:
            raise ConfigError("AIH_BOT_TOKEN is not set")
        if not TOKEN_RE.match(self.token):
            raise ConfigError("AIH_BOT_TOKEN does not look like a Telegram bot token")
        return self.token
