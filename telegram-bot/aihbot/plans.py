"""Plan configuration. The plan lives in the database, but its price and duration come from configuration, so the owner changes
them without a code change. Existing payments keep their own snapshot of price and duration."""
from . import audit
from .dbtx import tx
from .timeutil import iso, utcnow


def sync_plan(conn, premium, clock=utcnow):
    """Idempotent: makes the configured plan the only active plan. Returns the plan row."""
    now = iso(clock())
    with tx(conn):
        cur = conn.execute("SELECT * FROM billing_plan WHERE plan_id=?", (premium.plan_id,)).fetchone()
        conn.execute("UPDATE billing_plan SET is_active=0, updated_at=? WHERE plan_id<>? AND is_active=1", (now, premium.plan_id))
        if cur is None:
            conn.execute("INSERT INTO billing_plan(plan_id,name,description,stars_price,duration_days,currency,is_active,created_at,updated_at) VALUES(?,?,?,?,?,'XTR',1,?,?)",
                         (premium.plan_id, premium.plan_name, premium.plan_description, premium.stars_price, premium.duration_days, now, now))
            audit.record(conn, "SYSTEM", None, "PLAN_CREATED", "plan", premium.plan_id, clock=clock, stars_price=premium.stars_price, duration_days=premium.duration_days)
        elif (cur["name"], cur["description"], cur["stars_price"], cur["duration_days"], cur["is_active"]) != (premium.plan_name, premium.plan_description, premium.stars_price, premium.duration_days, 1):
            conn.execute("UPDATE billing_plan SET name=?, description=?, stars_price=?, duration_days=?, is_active=1, updated_at=? WHERE plan_id=?",
                         (premium.plan_name, premium.plan_description, premium.stars_price, premium.duration_days, now, premium.plan_id))
            audit.record(conn, "SYSTEM", None, "PLAN_UPDATED", "plan", premium.plan_id, clock=clock, old_price=cur["stars_price"], new_price=premium.stars_price,
                         old_days=cur["duration_days"], new_days=premium.duration_days)
    return active_plan(conn)


def active_plan(conn):
    return conn.execute("SELECT * FROM billing_plan WHERE is_active=1").fetchone()
