"""Shared fixtures. All databases are in-memory; all Telegram calls are fakes. No real channel, token, content or payment."""
import datetime as dt, json, sys, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # publishing/ on path

from aihpub import store                                        # noqa: E402
from aihpub.config import PubConfig                             # noqa: E402
from aihpub.states import CONTENT_TYPES                         # noqa: E402
from aihpub.templates import REQUIRED_SECTIONS                  # noqa: E402
from aihbot.timeutil import iso, utcnow                         # noqa: E402
from aihbot.telegram import TelegramError                       # noqa: E402

ADMIN = 9001
ADMIN2 = 9002
PUBLIC_CID = "-1001111111111"
PREMIUM_CID = "-1002222222222"


def cfg(**kw):
    base = dict(public_channel_id=PUBLIC_CID, premium_channel_id=PREMIUM_CID, admin_user_ids=frozenset({ADMIN, ADMIN2}),
                max_attempts=3, retry_backoff_seconds=60, max_backoff_seconds=3600, stale_job_seconds=600, enabled=True)
    base.update(kw)
    return PubConfig(**base)


def db():
    c = store.open_db(":memory:")
    c.isolation_level = None        # autocommit; explicit tx() blocks still get BEGIN IMMEDIATE
    return c


def _source(conn, source_id, tool_id):
    conn.execute("INSERT INTO source(source_id,tool_id,url,source_type,publisher,accessed_at,reliability,verification_status,content_hash,created_at) "
                 "VALUES(?,?,?,'OFFICIAL_PRICING','Vendor','2026-11-30T20:52:00Z','R1','CHECKED','h',?)",
                 (source_id, tool_id, "https://example.com/pricing", iso(utcnow())))


def _claim(conn, claim_id, tool_id, field_path, source_id, state="VERIFIED", expired=False):
    now = utcnow()
    verified_at = iso(now - dt.timedelta(days=2))
    expires_at = iso(now - dt.timedelta(days=1)) if expired else iso(now + dt.timedelta(days=30))
    conn.execute("INSERT INTO claim(claim_id,tool_id,field_path,statement,value_json,source_id,evidence_level,state,proposed_by,"
                 "verified_by,verified_at,expires_at,volatility,created_at,updated_at) VALUES(?,?,?,?,?,?,'E2',?,'human-researcher',?,?,?,'V1',?,?)",
                 (claim_id, tool_id, field_path, f"Statement for {field_path}", json.dumps({"value": "x"}), source_id,
                  state, "human-verifier" if state == "VERIFIED" else None,
                  verified_at if state == "VERIFIED" else None, expires_at if state == "VERIFIED" else None,
                  iso(now), iso(now)))
    conn.execute("INSERT OR IGNORE INTO evidence(source_id,excerpt,excerpt_sha256,created_at) VALUES(?,?,?,?)",
                 (source_id, "verbatim quote", "sha-" + claim_id, iso(now)))
    eid = conn.execute("SELECT evidence_id FROM evidence WHERE excerpt_sha256=?", ("sha-" + claim_id,)).fetchone()[0]
    conn.execute("INSERT OR IGNORE INTO claim_evidence(claim_id,evidence_id,role) VALUES(?,?,'PRIMARY')", (claim_id, eid))


_seq = [0]


def make_tool(conn, eligible=True, disputed_critical=False, expired_pricing=False, missing_pricing=False, missing_desc=False,
              editorial="APPROVED", verification="VERIFIED", illustrative=0):
    _seq[0] += 1
    tid = f"TL-{9000 + _seq[0]}"
    sid = f"SRC-{9000 + _seq[0]}"
    now = iso(utcnow())
    conn.execute("INSERT INTO tool(tool_id,name,slug,official_website_url,developer_name,primary_category,product_type,is_illustrative,"
                 "research_status,verification_status,editorial_status,record_json,created_at,updated_at) "
                 "VALUES(?,?,?,?,'Vendor','writing','WEB_APP',?,'COMPLETE',?,?,?,?,?)",
                 (tid, f"Tool {_seq[0]}", f"tool-{_seq[0]}", "https://example.com", illustrative, verification, editorial,
                  json.dumps({"pricing_model": "FREEMIUM"}), now, now))
    _source(conn, sid, tid)
    n = [0]
    def cl(field, **kw):
        n[0] += 1
        _claim(conn, f"CLM-{900000 + _seq[0] * 10 + n[0]}", tid, field, sid, **kw)
    if not missing_desc:
        cl("description")
    if not missing_pricing:
        cl("pricing_details.plans", expired=expired_pricing)
    if disputed_critical:
        cl("pricing_details.amounts", state="DISPUTED")
    if not eligible:
        conn.execute("UPDATE tool SET editorial_status='RESEARCHING', verification_status='UNVERIFIED' WHERE tool_id=?", (tid,))
    return tid


def make_workflow(conn, tool_ids, eligible=True):
    _seq[0] += 1
    wid = f"WF-{9000 + _seq[0]}"
    conn.execute("INSERT INTO workflow(workflow_id,slug,title,summary,problem_solved,primary_category,difficulty,expected_outcome,"
                 "verification_status,editorial_status,updated_at) VALUES(?,?,?,?,?,'writing','BEGINNER','Outcome',?,?,?)",
                 (wid, f"wf-{_seq[0]}", f"Workflow title {_seq[0]}", "A sufficiently long workflow summary",
                  "Problem", "VERIFIED" if eligible else "UNVERIFIED", "APPROVED" if eligible else "DRAFT", iso(utcnow())))
    for t in tool_ids:
        conn.execute("INSERT INTO workflow_tool(workflow_id,tool_id,role) VALUES(?,?,'REQUIRED')", (wid, t))
    return wid


def body_for(content_type, extra=""):
    parts = ["Post title", ""]
    for label in REQUIRED_SECTIONS[content_type]:
        parts.append(f"{label}: text for {label}")
        parts.append("")
    return ("\n".join(parts) + extra).strip()


def subjects(tools=(), workflows=()):
    return {"tool_ids": list(tools), "workflow_ids": list(workflows)}


class FakeClient:
    """Scripted Telegram fake. behaviors: 'ok' -> message id; 'timeout'/'net' -> code None; 429/500/400/403 -> that code."""
    def __init__(self, behaviors=None):
        self.behaviors = list(behaviors or [])
        self.calls = []
        self.edits = []
        self._mid = 1000

    def _next(self, default="ok"):
        return self.behaviors.pop(0) if self.behaviors else default

    def send_message(self, chat_id, text, reply_markup=None):
        self.calls.append((chat_id, text))
        b = self._next()
        if b == "ok":
            self._mid += 1
            return {"message_id": self._mid}
        if b in ("timeout", "net"):
            raise TelegramError("network error: TimeoutError", None)
        raise TelegramError(f"error {b}", b)

    def edit_message_text(self, chat_id, message_id, text, reply_markup=None):
        self.edits.append((chat_id, message_id, text))
        b = self._next()
        if b == "ok":
            return True
        if b in ("timeout", "net"):
            raise TelegramError("network error", None)
        raise TelegramError(f"error {b}", b)

    def get_me(self):
        return {"id": 424242, "username": "aih_test_bot"}

    def get_chat_member(self, chat_id, user_id):
        self.calls.append(("member", chat_id, user_id))
        b = self._next()
        if b == "ok":
            return {"status": "administrator", "can_post_messages": True}
        if b == "notadmin":
            return {"status": "member"}
        raise TelegramError("chat not found", 400)


def approved_publication(conn, c=None, content_type="TOOL_DISCOVERY", tools=None, audience="PUBLIC", also_premium=0, reviewer=ADMIN):
    """A publication carried through the full legitimate path: draft -> review -> approve."""
    from aihpub.service import PublishingService
    c = c or cfg()
    svc = PublishingService(conn, c)
    tools = tools if tools is not None else [make_tool(conn)]
    pid = svc.create_draft("ai_assistant", content_type, "Test post", body_for(content_type), subjects(tools), audience)
    svc.submit_for_review(ADMIN, pid)
    svc.approve(reviewer, pid)
    if also_premium:
        conn.execute("UPDATE pub_publication SET also_premium=1 WHERE publication_id=?", (pid,))
    return pid, svc
