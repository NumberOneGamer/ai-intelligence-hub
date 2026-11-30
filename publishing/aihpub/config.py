"""Phase 6 configuration from environment variables only. No secrets or channel ids are hardcoded; nothing is logged
that could expose the Premium channel. Production publishing is OFF unless AIH_PUB_ENABLED=true is set explicitly
(Phase 6 brief section 17: do not enable production publishing automatically)."""
import os, re
from dataclasses import dataclass, field

try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None

_PUBLIC_RE = re.compile(r"^(-100\d{5,15}|@[A-Za-z0-9_]{5,64})$")
_PRIVATE_RE = re.compile(r"^-100\d{5,15}$")


class ConfigError(Exception):
    pass


def _bool(e, key, default=False):
    raw = e.get(key, "").strip().lower()
    if not raw:
        return default
    if raw in ("1", "true", "yes"):
        return True
    if raw in ("0", "false", "no"):
        return False
    raise ConfigError(f"{key} must be true or false")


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


@dataclass(frozen=True)
class PubConfig:
    public_channel_id: str = ""            # -100... id or @username; empty = public publishing blocked
    premium_channel_id: str = ""           # -100... numeric id only (private channel); empty = Premium publishing blocked
    admin_user_ids: frozenset = frozenset()
    editorial_timezone: str = "UTC"        # planning/display only; storage is always UTC
    max_attempts: int = 3
    retry_backoff_seconds: int = 60        # first retry delay; doubles each attempt, capped
    max_backoff_seconds: int = 3600
    worker_poll_seconds: int = 30
    stale_job_seconds: int = 600           # a RUNNING job older than this is treated as interrupted
    enabled: bool = False                  # AIH_PUB_ENABLED: the production publishing switch, default off

    def channel_for(self, target_type):
        return self.public_channel_id if target_type == "PUBLIC" else self.premium_channel_id

    def validate(self):
        """Startup validation. A channel that is present but malformed is an error; a missing channel only blocks
        its own audience, never the other one (brief section 17)."""
        if self.public_channel_id and not _PUBLIC_RE.match(self.public_channel_id):
            raise ConfigError("AIH_PUB_PUBLIC_CHANNEL_ID must be a -100... channel id or @username")
        if self.premium_channel_id and not _PRIVATE_RE.match(self.premium_channel_id):
            raise ConfigError("AIH_PUB_PREMIUM_CHANNEL_ID must be a numeric -100... id (private channel, no public username)")
        if ZoneInfo is not None:
            try:
                ZoneInfo(self.editorial_timezone)
            except Exception:
                raise ConfigError(f"AIH_PUB_TIMEZONE is not a known IANA timezone: {self.editorial_timezone!r}")
        if self.enabled and not self.admin_user_ids:
            raise ConfigError("AIH_ADMIN_USER_IDS is required when publishing is enabled")
        return self

    @classmethod
    def from_env(cls, environ=None):
        e = os.environ if environ is None else environ
        admins = set()
        for part in e.get("AIH_ADMIN_USER_IDS", "").split(","):
            part = part.strip()
            if not part:
                continue
            if not part.isdigit() or int(part) <= 0:
                raise ConfigError("AIH_ADMIN_USER_IDS must be comma separated positive integers")
            admins.add(int(part))
        premium = e.get("AIH_PUB_PREMIUM_CHANNEL_ID", "").strip() or e.get("AIH_PREMIUM_CHANNEL_ID", "").strip()
        return cls(
            public_channel_id=e.get("AIH_PUB_PUBLIC_CHANNEL_ID", "").strip(),
            premium_channel_id=premium,
            admin_user_ids=frozenset(admins),
            editorial_timezone=e.get("AIH_PUB_TIMEZONE", "UTC").strip() or "UTC",
            max_attempts=_int(e, "AIH_PUB_MAX_ATTEMPTS", 3, 1, 10),
            retry_backoff_seconds=_int(e, "AIH_PUB_RETRY_BACKOFF_SECONDS", 60, 5, 3600),
            max_backoff_seconds=_int(e, "AIH_PUB_MAX_BACKOFF_SECONDS", 3600, 60, 86400),
            worker_poll_seconds=_int(e, "AIH_PUB_WORKER_POLL_SECONDS", 30, 5, 3600),
            stale_job_seconds=_int(e, "AIH_PUB_STALE_JOB_SECONDS", 600, 60, 86400),
            enabled=_bool(e, "AIH_PUB_ENABLED")).validate()

    def describe(self):
        """Admin-facing view. The Premium channel id is masked so it cannot leak into logs or public content."""
        def mask(cid):
            return (cid[:5] + "..." + cid[-2:]) if cid.startswith("-100") else cid
        return {"public_channel_id": self.public_channel_id or "(not configured)",
                "premium_channel_id": mask(self.premium_channel_id) if self.premium_channel_id else "(not configured)",
                "premium_channel_configured": bool(self.premium_channel_id),
                "admin_count": len(self.admin_user_ids), "editorial_timezone": self.editorial_timezone,
                "max_attempts": self.max_attempts, "enabled": self.enabled}
