"""Operational event foundation (Phase 7 will build on it). Whitelisted events, whitelisted property keys,
no message text, no raw Telegram id (salted hash for unique-user counting only)."""
import hashlib, json, secrets, time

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
    def __init__(self, conn):
        self.c = conn
        row = conn.execute("SELECT value FROM bot_meta WHERE key='analytics_salt'").fetchone()
        if row is None:
            conn.execute("INSERT INTO bot_meta(key,value) VALUES('analytics_salt',?)", (secrets.token_hex(16),)); conn.commit()
            row = conn.execute("SELECT value FROM bot_meta WHERE key='analytics_salt'").fetchone()
        self.salt = row[0]

    def record(self, name, user_id=None, **props):
        allowed = EVENT_SCHEMAS.get(name)
        if allowed is None:
            return False
        clean = {k: v for k, v in props.items() if k in allowed and isinstance(v, (int, str, bool)) and len(str(v)) <= 40}
        h = hashlib.sha256(f"{self.salt}:{user_id}".encode()).hexdigest()[:16] if user_id else None
        self.c.execute("INSERT INTO bot_event(ts,name,user_hash,props_json) VALUES(?,?,?,?)",
                       (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), name, h, json.dumps(clean, sort_keys=True)))
        self.c.commit()
        return True

    def daily_counts(self):
        rows = self.c.execute("SELECT substr(ts,1,10) d, name, count(*) n, count(DISTINCT user_hash) u FROM bot_event GROUP BY 1,2 ORDER BY 1,2").fetchall()
        return [dict(r) for r in rows]
