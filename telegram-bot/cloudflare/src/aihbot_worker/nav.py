"""Navigation state: where a user came from and their last search. Stored in D1 (a Worker has no reliable process memory).
Reads are lazy and cached per request; writes are queued and flushed in the request's single batch."""
from .timeutil import iso, utcnow


class NavState:
    def __init__(self, db, clock=utcnow):
        self.db, self.clock = db, clock
        self._c, self._dirty, self._deleted = {}, set(), set()

    def _e(self, uid):
        return self._c.setdefault(uid, {"back": None, "search": None, "search_set": False})

    def set_back(self, uid, callback):
        self._e(uid)["back"] = callback
        self._dirty.add(uid); self._deleted.discard(uid)

    def set_search(self, uid, query):
        e = self._e(uid)
        e["search"], e["search_set"] = query, True
        self._dirty.add(uid); self._deleted.discard(uid)

    async def back(self, uid):
        e = self._e(uid)
        if e["back"] is None:
            row = None if uid in self._deleted else await self.db.first("SELECT back FROM bot_nav WHERE user_id=?", (uid,))
            e["back"] = row["back"] if row else "h"
        return e["back"]

    async def search(self, uid):
        e = self._e(uid)
        if not e["search_set"]:
            row = None if uid in self._deleted else await self.db.first("SELECT search FROM bot_nav WHERE user_id=?", (uid,))
            e["search"], e["search_set"] = (row["search"] if row else None), True
        return e["search"]

    def clear(self, uid):
        self._c.pop(uid, None); self._dirty.discard(uid); self._deleted.add(uid)

    async def statements(self):
        out, now = [], iso(self.clock())
        for uid in self._dirty:
            e = self._c[uid]
            sset = 1 if e["search_set"] else 0
            out.append(("INSERT INTO bot_nav(user_id,back,search,updated_at) VALUES(?,COALESCE(?,'h'),?,?) ON CONFLICT(user_id) DO UPDATE SET "
                        "back=COALESCE(?, bot_nav.back), search=CASE WHEN ?=1 THEN ? ELSE bot_nav.search END, updated_at=excluded.updated_at",
                        (uid, e["back"], e["search"] if sset else None, now, e["back"], sset, e["search"])))
        for uid in self._deleted:
            out.append(("DELETE FROM bot_nav WHERE user_id=?", (uid,)))
        self._dirty, self._deleted = set(), set()
        return out
