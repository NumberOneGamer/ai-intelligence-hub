"""Shared fixtures. Every database is in memory, every record is SYNTHETIC (admin_meta.data_origin = SYNTHETIC), no Telegram call exists."""
import datetime as dt, sys, unittest, itertools
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "publishing" / "tests"))

from aihadmin import _deps  # noqa: E402,F401
from aihadmin import db as admindb  # noqa: E402
from aihadmin.auth import AuthService  # noqa: E402
from aihadmin.config import DashConfig  # noqa: E402
from aihadmin.wiring import build_app, build_backend  # noqa: E402
from aihbot.timeutil import iso, parse  # noqa: E402
from aihpub.config import PubConfig  # noqa: E402
import helpers as ph  # noqa: E402  (publishing test fixtures)

OWNER_TG, ADMIN_TG, EDITOR_TG = 9001, 9002, 9003
PW = "correct horse battery staple"
_pay = itertools.count(1)


class Clock:
    def __init__(self):
        self.now = parse("2026-12-01T12:00:00Z")

    def __call__(self):
        return self.now

    def advance(self, **kw):
        self.now += dt.timedelta(**kw)


def cfg(**kw):
    base = dict(admin_user_ids=frozenset({OWNER_TG, ADMIN_TG, EDITOR_TG}), secure_cookies=False, export_max_rows=50)
    base.update(kw)
    return DashConfig(**base).validate()


def pubcfg(enabled=False):
    return PubConfig(public_channel_id=ph.PUBLIC_CID, premium_channel_id=ph.PREMIUM_CID, admin_user_ids=frozenset({OWNER_TG, ADMIN_TG, EDITOR_TG}), enabled=enabled)


class Env:
    def __init__(self, origin="SYNTHETIC", **cfgkw):
        self.clock = Clock()
        self.conn = admindb.open_db(":memory:")
        self.conn.execute("UPDATE admin_meta SET value=? WHERE key='data_origin'", (origin,))
        self.cfg = cfg(**cfgkw)
        self.pubcfg = pubcfg()
        self.backend, self.auth = build_backend(self.cfg, self.conn, self.pubcfg, self.clock)
        self.auth.bootstrap_owner("owner", OWNER_TG, PW)
        self.p = {}
        for role, user, tg in (("OWNER", "owner", OWNER_TG), ("ADMIN", "admin1", ADMIN_TG), ("EDITOR", "editor1", EDITOR_TG), ("VIEWER", "viewer1", None)):
            if role != "OWNER":
                self.auth._insert(user, PW, role, tg, 1)
            self.p[role] = self.login(user)

    def login(self, user, pw=PW, ip="1.1.1.1"):
        return self.auth.login(user, pw, ip)[1]

    # ---- synthetic seeding (SQL only for test setup; the code under test never writes these tables directly) ----
    def plan(self, price=250, days=30):
        self.conn.execute("INSERT OR IGNORE INTO billing_plan(plan_id,name,description,stars_price,duration_days,currency,is_active,created_at,updated_at) VALUES('ai-insider','AI Insider','Synthetic plan',?,?, 'XTR',1,?,?)",
                          (price, days, iso(self.clock()), iso(self.clock())))

    def user(self, uid, first="2026-11-01T00:00:00Z", last="2026-11-30T00:00:00Z", status="ACTIVE"):
        self.conn.execute("INSERT INTO bot_user(user_id,first_seen_at,last_seen_at,status) VALUES(?,?,?,?)", (uid, first, last, status))

    def payment(self, uid, status="PAID", amount=250, paid="2026-11-20T10:00:00Z", created="2026-11-20T09:00:00Z", charge=None, precheckout=True, received=None):
        self.plan()
        n = next(_pay)
        self.conn.execute("INSERT INTO billing_payment(internal_reference,user_id,plan_id,duration_days,telegram_payment_payload,telegram_charge_id,currency,total_amount,status,payer_user_id,received_currency,received_amount,precheckout_ok_at,created_at,expires_at,paid_at,updated_at) "
                          "VALUES(?,?,?,30,?,?,'XTR',?,?,?,?,?,?,?,?,?,?)",
                          (f"SYN-REF-{n:04d}", uid, "ai-insider", f"synthetic-payload-{n:06d}-xxxxxxxx", charge or (f"SYN-CHARGE-{n}" if status in ("PAID", "REFUNDED") else None), amount, status,
                           uid if status in ("PAID", "REFUNDED", "REVIEW") else None, "XTR" if status in ("PAID", "REFUNDED") else None, received if received is not None else (amount if status in ("PAID", "REFUNDED") else None),
                           created if precheckout else None, created, "2030-01-01T00:00:00Z" if status == "PENDING" else "2026-11-21T00:00:00Z", paid if status in ("PAID", "REFUNDED") else None, created))
        return self.conn.execute("SELECT max(payment_id) FROM billing_payment").fetchone()[0]

    def membership(self, uid, status="ACTIVE", source="PAYMENT", starts="2026-11-20T10:00:00Z", expires="2026-12-20T10:00:00Z", cancelled=None, entitlement=True):
        self.plan()
        self.conn.execute("INSERT INTO billing_membership(user_id,plan_id,status,source,starts_at,expires_at,cancelled_at,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?)", (uid, "ai-insider", status, source, starts, expires, cancelled, starts, starts))
        if entitlement:
            self.conn.execute("INSERT INTO billing_entitlement(user_id,entitlement_type,status,granted_at,expires_at) VALUES(?,'PREMIUM','ACTIVE',?,?)", (uid, starts, expires))

    def refund(self, payment_id, status="REQUESTED", completed=None, uid=1):
        row = self.conn.execute("SELECT telegram_charge_id FROM billing_payment WHERE payment_id=?", (payment_id,)).fetchone()
        self.conn.execute("INSERT INTO billing_refund(payment_id,requested_by,reason,status,telegram_charge_id,requested_at,updated_at,completed_at) VALUES(?,?,?,?,?,?,?,?)",
                          (payment_id, uid, "synthetic reason", status, row[0] or "SYN", "2026-11-25T00:00:00Z", "2026-11-25T00:00:00Z", completed))

    def publication(self, approved=True):
        pid, svc = ph.approved_publication(self.conn, self.pubcfg) if approved else (None, None)
        return pid

    def draft(self):
        from aihpub.service import PublishingService
        svc = PublishingService(self.conn, self.pubcfg, self.clock)
        tid = ph.make_tool(self.conn)
        return svc.create_draft("ai_assistant", "TOOL_DISCOVERY", "Test post", ph.body_for("TOOL_DISCOVERY"), ph.subjects([tid]), "PUBLIC")


class Base(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.b = self.e.backend
        self.p = self.e.p
