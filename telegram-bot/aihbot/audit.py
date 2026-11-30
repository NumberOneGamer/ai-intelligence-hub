"""Append-only billing audit trail. record() never commits: it joins the caller's transaction, so an audit row exists
if and only if the state change it describes was committed. Metadata is scrubbed: no tokens, no invite links, no payloads."""
import json
from .timeutil import iso, utcnow
from .config import redact

_FORBIDDEN = ("token", "secret", "password", "link", "payload", "authorization")
FAILURE_EVENTS = ("PRECHECKOUT_REJECTED", "PAYMENT_UNMATCHED", "PAYMENT_REVIEW", "PAYMENT_DUPLICATE_CHARGE", "PAYMENT_PROCESSING_ERROR",
                  "PROVISIONING_FAILED", "OUTBOX_FAILED", "REFUND_FAILED", "REFUND_OUTCOME_UNKNOWN", "UNAUTHORIZED_ADMIN_ACTION", "UNENTITLED_JOIN")


def scrub(meta):
    out = {}
    for k, v in (meta or {}).items():
        if any(f in k.lower() for f in _FORBIDDEN):
            continue
        out[k] = v if isinstance(v, (int, float, bool, type(None))) else redact(v)[:300]
    return out


def record(conn, actor_type, actor_id, event_type, entity_type, entity_id=None, user_id=None, clock=utcnow, **meta):
    conn.execute("INSERT INTO billing_audit_event(ts,actor_type,actor_id,event_type,entity_type,entity_id,user_id,metadata_json) VALUES(?,?,?,?,?,?,?,?)",
                 (iso(clock()), actor_type, None if actor_id is None else str(actor_id), event_type, entity_type,
                  None if entity_id is None else str(entity_id), user_id, json.dumps(scrub(meta), sort_keys=True)))
