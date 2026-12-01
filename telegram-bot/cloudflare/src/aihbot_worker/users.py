"""User profile service (async D1). Stores only: Telegram user id, first/last interaction, status, onboarding flag, preferences."""
from .taxonomy import PRIMARY_CATEGORIES
from .timeutil import iso, utcnow

PRICING_PREFS = ("any", "free", "freemium", "oss")


def valid_user_id(v):
    return isinstance(v, int) and not isinstance(v, bool) and 0 < v < 2 ** 52


class UserService:
    def __init__(self, db, clock=utcnow):
        self.db, self.clock = db, clock

    async def touch(self, user_id):
        """Create on first contact, update last_seen otherwise. Returns (user_row, is_new)."""
        if not valid_user_id(user_id):
            raise ValueError("invalid user id")
        t = iso(self.clock())
        row = await self.get(user_id)
        if row is None:
            await self.db.execute("INSERT OR IGNORE INTO bot_user(user_id,first_seen_at,last_seen_at) VALUES(?,?,?)", (user_id, t, t))
            return await self.get(user_id), True
        await self.db.execute("UPDATE bot_user SET last_seen_at=?, status='ACTIVE' WHERE user_id=?", (t, user_id))
        row = dict(row, last_seen_at=t, status="ACTIVE")
        return row, False

    async def get(self, user_id):
        return await self.db.first("SELECT * FROM bot_user WHERE user_id=?", (user_id,))

    async def mark_blocked(self, user_id):
        await self.db.execute("UPDATE bot_user SET status='BLOCKED' WHERE user_id=?", (user_id,))

    async def mark_onboarded(self, user_id):
        """Returns True only the first time."""
        res = await self.db.execute("UPDATE bot_user SET onboarded=1 WHERE user_id=? AND onboarded=0", (user_id,))
        return res.changes == 1

    async def categories(self, user_id):
        return sorted(r["category"] for r in await self.db.all("SELECT category FROM bot_pref_category WHERE user_id=?", (user_id,)))

    async def toggle_category(self, user_id, category):
        if category not in PRIMARY_CATEGORIES or await self.get(user_id) is None:
            raise ValueError("invalid category or user")
        if category in await self.categories(user_id):
            await self.db.execute("DELETE FROM bot_pref_category WHERE user_id=? AND category=?", (user_id, category))
        else:
            await self.db.execute("INSERT OR IGNORE INTO bot_pref_category(user_id,category) VALUES(?,?)", (user_id, category))
        return await self.categories(user_id)

    async def pricing(self, user_id):
        r = await self.db.first("SELECT value FROM bot_pref WHERE user_id=? AND key='pricing'", (user_id,))
        return r["value"] if r else "any"

    async def set_pricing(self, user_id, value):
        if value not in PRICING_PREFS or await self.get(user_id) is None:
            raise ValueError("invalid pricing preference or user")
        await self.db.execute("INSERT INTO bot_pref(user_id,key,value) VALUES(?, 'pricing', ?) ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value", (user_id, value))

    async def delete(self, user_id):
        await self.db.execute("DELETE FROM bot_user WHERE user_id=?", (user_id,))
