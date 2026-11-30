import sqlite3, json, hashlib, os, re, time
from pathlib import Path
from .enums import *

SCHEMA = Path(__file__).with_name("schema.sql")


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def connect(path=":memory:"):
    c = sqlite3.connect(path)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    c.executescript(SCHEMA.read_text())
    return c


def next_id(c, name, prefix, width):
    row = c.execute("SELECT value FROM counters WHERE name=?", (name,)).fetchone()
    v = (row[0] if row else 0) + 1
    c.execute("INSERT INTO counters(name,value) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", (name, v))
    return f"{prefix}{v:0{width}d}"


def log(c, level, event, **detail):
    detail = {k: v for k, v in detail.items() if k.lower() not in {"api_key", "authorization", "token", "password"}}
    c.execute("INSERT INTO research_log(ts,level,event,detail_json) VALUES(?,?,?,?)", (now(), level, event, json.dumps(detail, default=str)))


def audit(c, actor, action, subject_type, subject_id, **detail):
    c.execute("INSERT INTO audit_event(ts,actor,action,subject_type,subject_id,detail_json) VALUES(?,?,?,?,?,?)",
              (now(), actor, action, subject_type, subject_id, json.dumps(detail, default=str)))


def slugify(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if len(s) < 2:
        raise ValueError("name produces an invalid slug")
    return s[:60]


class ValidationError(ValueError):
    pass


def validate_tool_fields(f):
    errs = []
    if not (1 <= len(f.get("name", "")) <= 80): errs.append("name must be 1-80 chars")
    if f.get("primary_category") not in PRIMARY_CATEGORIES: errs.append("unknown primary_category")
    if f.get("product_type") not in PRODUCT_TYPES: errs.append("unknown product_type")
    if not str(f.get("official_website_url", "")).startswith("https://"): errs.append("official_website_url must be https")
    for k, allowed in (("pricing_model", PRICING_MODELS), ("open_source_status", OPEN_SOURCE),
                       ("api_availability", API_AVAIL), ("availability_status", AVAILABILITY)):
        if k in f and f[k] not in allowed: errs.append(f"{k} invalid: {f[k]!r}")
    for k in ("free_plan_available", "trial_available"):
        if k in f and f[k] not in TRI: errs.append(f"{k} must be true/false/UNKNOWN (never null/guessed)")
    if f.get("open_source_status") == "OPEN_SOURCE" and not f.get("licence_spdx"): errs.append("OPEN_SOURCE needs licence_spdx")
    if errs:
        raise ValidationError("; ".join(errs))


def add_tool(c, f, actor="operator"):
    """Create a tool record. Never VERIFIED; editorial_status starts at RESEARCHING."""
    validate_tool_fields(f)
    tid = next_id(c, "tool", "TL-", 4)
    cols = {"name", "official_website_url", "developer_name", "primary_category", "product_type"}
    rec = {k: v for k, v in f.items() if k not in cols}
    t = now()
    try:
        c.execute("""INSERT INTO tool(tool_id,name,slug,official_website_url,developer_name,aliases_json,primary_category,
                     product_type,record_json,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                  (tid, f["name"], slugify(f["name"]), f["official_website_url"], f.get("developer_name"),
                   json.dumps(f.get("aliases", [])), f["primary_category"], f["product_type"], json.dumps(rec), t, t))
    except sqlite3.IntegrityError as e:
        raise ValidationError(f"duplicate or invalid tool: {e}")
    audit(c, actor, "tool.create", "tool", tid, name=f["name"])
    return tid


def update_tool_record(c, tool_id, changes, actor="operator"):
    """Safe update: bumps record_version, keeps the previous record in the audit log (history preserved)."""
    row = c.execute("SELECT record_json, record_version FROM tool WHERE tool_id=?", (tool_id,)).fetchone()
    if not row: raise ValidationError("no such tool")
    old = json.loads(row["record_json"])
    new = dict(old); new.update(changes)
    full = dict(old); full.update(changes)
    audit(c, actor, "tool.update", "tool", tool_id, previous=old, changes=changes)
    c.execute("UPDATE tool SET record_json=?, record_version=record_version+1, updated_at=? WHERE tool_id=?",
              (json.dumps(new), now(), tool_id))
