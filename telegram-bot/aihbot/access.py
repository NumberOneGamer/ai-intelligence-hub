"""Content access control. The ONLY place that decides whether a user may read full premium content.
Phase 4 has no payments: nobody is entitled unless an explicit development-only fixture lists their id.
Phase 5 replaces EntitlementProvider with a real implementation; callers do not change."""
import enum, logging

log = logging.getLogger("aihbot.access")


class AccessLevel(enum.Enum):
    PUBLIC = "PUBLIC"
    PREMIUM = "PREMIUM"

    @classmethod
    def parse(cls, v):
        return cls(v)


class EntitlementProvider:
    def has_premium(self, user_id):  # pragma: no cover - interface
        raise NotImplementedError


class NoEntitlements(EntitlementProvider):
    """Production default for Phase 4."""
    def has_premium(self, user_id):
        return False


class DevFixtureEntitlements(EntitlementProvider):
    """Development-only test fixture. Config refuses to build it outside AIH_ENV=development."""
    def __init__(self, user_ids):
        self.ids = frozenset(int(i) for i in user_ids)
        log.warning("development premium fixture active for %d user id(s)", len(self.ids))

    def has_premium(self, user_id):
        return user_id in self.ids


class AccessPolicy:
    def __init__(self, provider=None):
        self.provider = provider or NoEntitlements()

    def can_read_full(self, user_id, level):
        level = AccessLevel.parse(level) if not isinstance(level, AccessLevel) else level
        if level is AccessLevel.PUBLIC:
            return True
        if not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0:
            return False
        return bool(self.provider.has_premium(user_id))

    def can_preview(self, level):
        return True   # previews are teaser text only, safe for everyone


def policy_from_config(cfg):
    if cfg.dev_premium_user_ids and cfg.env == "development":
        return AccessPolicy(DevFixtureEntitlements(cfg.dev_premium_user_ids))
    return AccessPolicy(NoEntitlements())
