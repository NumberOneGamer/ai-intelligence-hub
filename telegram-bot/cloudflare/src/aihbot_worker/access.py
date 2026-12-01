"""Content access control (async). The ONLY place that decides whether a user may read full premium content.
Premium = an active billing membership row in D1 that has not expired. PUBLIC content needs no query."""
import enum

from .timeutil import iso, utcnow


class AccessLevel(enum.Enum):
    PUBLIC = "PUBLIC"
    PREMIUM = "PREMIUM"

    @classmethod
    def parse(cls, v):
        return cls(v)


class AccessPolicy:
    def __init__(self, db=None, clock=utcnow):
        self.db, self.clock = db, clock

    async def has_premium(self, user_id):
        if self.db is None or not isinstance(user_id, int) or isinstance(user_id, bool) or user_id <= 0:
            return False
        m = await self.db.first("SELECT status, expires_at FROM billing_membership WHERE user_id=?", (user_id,))
        return bool(m and m["status"] in ("ACTIVE", "EXPIRING_SOON", "CANCELLED") and m["expires_at"] > iso(self.clock()))

    async def can_read_full(self, user_id, level):
        level = AccessLevel.parse(level) if not isinstance(level, AccessLevel) else level
        if level is AccessLevel.PUBLIC:
            return True
        return await self.has_premium(user_id)
