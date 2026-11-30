"""Conversation/navigation state: where a user came from and their last search. In memory, expires, bounded."""
import time
from collections import OrderedDict


class NavState:
    def __init__(self, ttl=3600, max_users=5000, clock=time.monotonic):
        self.ttl, self.max, self.clock = ttl, max_users, clock
        self._d = OrderedDict()

    def _entry(self, uid):
        now = self.clock()
        e = self._d.get(uid)
        if e and now - e["t"] > self.ttl:
            del self._d[uid]; e = None
        if e is None:
            e = {"t": now, "back": "h", "search": None}
            self._d[uid] = e
            while len(self._d) > self.max:
                self._d.popitem(last=False)
        e["t"] = now
        self._d.move_to_end(uid)
        return e

    def set_back(self, uid, callback):
        self._entry(uid)["back"] = callback

    def back(self, uid):
        return self._entry(uid)["back"]

    def set_search(self, uid, query):
        self._entry(uid)["search"] = query

    def search(self, uid):
        return self._entry(uid)["search"]

    def clear(self, uid):
        self._d.pop(uid, None)
