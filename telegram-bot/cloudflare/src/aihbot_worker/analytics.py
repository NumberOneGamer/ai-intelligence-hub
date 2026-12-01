"""Operational event foundation. Whitelisted events and property keys, no message text, no raw Telegram id (salted hash only).
record() only queues; flush() writes the queued events (and navigation state) in ONE D1 batch at the end of the request."""
import hashlib
import json
import secrets

from .timeutil import iso, utcnow

EVENT_SCHEMAS = {
    "bot_started": set(), "onboarding_completed": set(),
    "search_performed": {"result_count", "query_length"},      # never the query text
    "category_opened": {"category"},
    "tool_viewed": {"category"},                                # never an internal id
    "workflow_viewed": {"access", "full"},
    "premium_preview_opened": {"kind"},
    "support_opened": {"topic"},
}


class Analytics:
    def __init__(self, db, clock=utcnow):
        self.db, self.clock = db, clock
        self.pending = []

    def record(self, name, user_id=None, **props):
        allowed = EVENT_SCHEMAS.get(name)
        if allowed is None:
            return False
        clean = {k: v for k, v in props.items() if k in allowed and isinstance(v, (int, str, bool)) and len(str(v)) <= 40}
        self.pending.append((name, user_id, json.dumps(clean, sort_keys=True), iso(self.clock())))
        return True

    async def statements(self):
        """Queued events as batch statements. Reads (or creates) the salt only when there is something to write."""
        if not self.pending:
            return []
        row = await self.db.first("SELECT value FROM bot_meta WHERE key='analytics_salt'")
        if row is None:
            await self.db.execute("INSERT OR IGNORE INTO bot_meta(key,value) VALUES('analytics_salt',?)", (secrets.token_hex(16),))
            row = await self.db.first("SELECT value FROM bot_meta WHERE key='analytics_salt'")
        salt = row["value"]
        out = []
        for name, uid, props, ts in self.pending:
            h = hashlib.sha256(f"{salt}:{uid}".encode()).hexdigest()[:16] if uid else None
            out.append(("INSERT INTO bot_event(ts,name,user_hash,props_json) VALUES(?,?,?,?)", (ts, name, h, props)))
        self.pending = []
        return out
