"""Append-only dashboard audit trail (admin_audit). Metadata is scrubbed: secrets, tokens, links and payloads never stored."""
import json
from . import _deps  # noqa: F401
from aihbot.config import redact
from aihbot.timeutil import iso, utcnow

_FORBIDDEN = ("token", "secret", "password", "link", "payload", "authorization", "cookie", "hash")


def scrub(meta):
    out = {}
    for k, v in (meta or {}).items():
        if any(f in str(k).lower() for f in _FORBIDDEN):
            continue
        out[str(k)] = v if isinstance(v, (int, float, bool, type(None))) else redact(str(v))[:300]
    return out


def record(conn, principal, action, entity_type, entity_id=None, result="OK", reason=None, clock=utcnow, **meta):
    """Never raises into the caller's business flow for an audit-only write problem except by propagating the sqlite error:
    an action whose audit cannot be written must not be reported as done, so callers write audit inside the same flow."""
    conn.execute("INSERT INTO admin_audit(ts,actor_admin_id,actor_role,action,entity_type,entity_id,result,reason,metadata_json) VALUES(?,?,?,?,?,?,?,?,?)",
                 (iso(clock()), getattr(principal, "admin_id", None), getattr(principal, "role", None), action, entity_type,
                  None if entity_id is None else str(entity_id), result, None if reason is None else str(reason)[:300],
                  json.dumps(scrub(meta), sort_keys=True)))
