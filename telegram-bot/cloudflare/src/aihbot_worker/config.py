"""Worker configuration. Secrets come from Worker secrets (TELEGRAM_BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET); everything else from [vars].
There is NO default price, duration or channel: a missing value disables billing instead of inventing one."""
import re

_REDACT = re.compile(r"\d{6,}:[A-Za-z0-9_\-]{20,}")


def redact(value):
    return _REDACT.sub("[redacted-token]", str(value))


class Config:
    def __init__(self, env):
        g = lambda k, d="": (str(env.get(k)) if isinstance(env, dict) and env.get(k) is not None else (str(getattr(env, k, None)) if not isinstance(env, dict) and getattr(env, k, None) is not None else d))
        self.bot_token = g("TELEGRAM_BOT_TOKEN")
        self.api_base = g("TELEGRAM_API_BASE", "https://api.telegram.org")      # override only for local mock-server tests
        self.webhook_secret = g("TELEGRAM_WEBHOOK_SECRET")
        self.plan_id = g("PREMIUM_PLAN_ID")
        self.plan_name = g("PREMIUM_PLAN_NAME", "AIH Premium")
        self.plan_description = g("PREMIUM_PLAN_DESCRIPTION", "Premium membership")
        self.support_contact = g("SUPPORT_CONTACT")
        self.channel_id = g("PREMIUM_CHANNEL_ID")
        self.stars_price = self._int(g("PREMIUM_STARS_PRICE"))
        self.duration_days = self._int(g("PREMIUM_DURATION_DAYS"))
        self.invoice_ttl_minutes = self._int(g("INVOICE_TTL_MINUTES", "60")) or 60
        self.refunds_enabled = g("REFUNDS_ENABLED", "false").lower() == "true"   # refund processing needs this AND an owner id
        self.pub_enabled = g("PUB_ENABLED", "false").lower() == "true"             # sending to channels; everything else (drafts, dry runs) works without it
        self.public_channel_id = g("PUBLIC_CHANNEL_ID")
        self.public_channel_username = g("PUBLIC_CHANNEL_USERNAME").lstrip("@")   # public join link; the membership gate is on only when this and PUBLIC_CHANNEL_ID are set
        self.pub_daily_cap = self._int(g("PUB_DAILY_CAP", "3")) or 3
        self.owner_id = self._int(g("OWNER_TELEGRAM_ID"))                         # numeric Telegram id of the single owner; unset = every owner command is refused

    @staticmethod
    def _int(v):
        try:
            return int(v)
        except (TypeError, ValueError):
            return None

    def billing_ready(self):
        return bool(self.plan_id and re.match(r"^[a-z0-9]{1,40}$", self.plan_id) and self.stars_price and 0 < self.stars_price <= 100000
                    and self.duration_days and 1 <= self.duration_days <= 366)

    def problems(self):
        p = []
        if not self.bot_token:
            p.append("TELEGRAM_BOT_TOKEN")
        if not self.webhook_secret:
            p.append("TELEGRAM_WEBHOOK_SECRET")
        return p
