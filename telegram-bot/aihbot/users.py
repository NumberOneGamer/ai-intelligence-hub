"""User profile service. Stores only: Telegram user id, first/last interaction, status, onboarding flag, preferences."""
import time
from ._engine import ENGINE_DIR  # noqa: F401
from aih.enums import PRIMARY_CATEGORIES

PRICING_PREFS = ("any", "free", "freemium", "oss")


def valid_user_id(v):
    return isinstance(v, int) and not isinstance(v, bool) and 0 < v < 2 ** 52


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class UserService:
    def __init__(self, conn):
        self.c = conn

    def touch(self, user_id):
        """Create on first contact, update last_seen otherwise. Returns (user_row, is_new)."""
        if not valid_user_id(user_id):
            raise ValueError("invalid user id")
        row = self.c.execute("SELECT * FROM bot_user WHERE user_id=?", (user_id,)).fetchone()
        t = _now()
        if row is None:
            self.c.execute("INSERT INTO bot_user(user_id,first_seen_at,last_seen_at) VALUES(?,?,?)", (user_id, t, t)); is_new = True
        else:
            self.c.execute("UPDATE bot_user SET last_seen_at=?, status='ACTIVE' WHERE user_id=?", (t, user_id)); is_new = False
        self.c.commit()
        return self.get(user_id), is_new

    def get(self, user_id):
        return self.c.execute("SELECT * FROM bot_user WHERE user_id=?", (user_id,)).fetchone()

    def is_blocked(self, user_id):
        r = self.get(user_id)
        return bool(r and r["status"] == "BLOCKED")

    def mark_blocked(self, user_id):
        self.c.execute("UPDATE bot_user SET status='BLOCKED' WHERE user_id=?", (user_id,)); self.c.commit()

    def mark_onboarded(self, user_id):
        """Returns True only the first time."""
        cur = self.c.execute("UPDATE bot_user SET onboarded=1 WHERE user_id=? AND onboarded=0", (user_id,)); self.c.commit()
        return cur.rowcount == 1

    def categories(self, user_id):
        return sorted(r[0] for r in self.c.execute("SELECT category FROM bot_pref_category WHERE user_id=?", (user_id,)))

    def toggle_category(self, user_id, category):
        if category not in PRIMARY_CATEGORIES or self.get(user_id) is None:
            raise ValueError("invalid category or user")
        if category in self.categories(user_id):
            self.c.execute("DELETE FROM bot_pref_category WHERE user_id=? AND category=?", (user_id, category))
        else:
            self.c.execute("INSERT INTO bot_pref_category(user_id,category) VALUES(?,?)", (user_id, category))
        self.c.commit()
        return self.categories(user_id)

    def pricing(self, user_id):
        r = self.c.execute("SELECT value FROM bot_pref WHERE user_id=? AND key='pricing'", (user_id,)).fetchone()
        return r[0] if r else "any"

    def set_pricing(self, user_id, value):
        if value not in PRICING_PREFS or self.get(user_id) is None:
            raise ValueError("invalid pricing preference or user")
        self.c.execute("INSERT INTO bot_pref(user_id,key,value) VALUES(?, 'pricing', ?) ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value", (user_id, value))
        self.c.commit()

    def delete(self, user_id):
        self.c.execute("DELETE FROM bot_user WHERE user_id=?", (user_id,)); self.c.commit()
