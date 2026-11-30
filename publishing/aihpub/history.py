"""Append-only publication history. record() joins the caller's transaction (never commits), so a history row exists
if and only if the state change it describes was committed. Metadata is scrubbed: no tokens, invite links, payloads
or Premium channel ids."""
import json
from .store import write
from ._deps import BOT_DIR  # noqa: F401
from aihbot.config import redact
from aihbot.timeutil import iso, utcnow

_FORBIDDEN = ("token", "secret", "password", "link", "payload", "authorization", "channel_id")


def scrub(meta):
    out = {}
    for k, v in (meta or {}).items():
        if any(f in k.lower() for f in _FORBIDDEN):
            continue
        out[k] = v if isinstance(v, (int, float, bool, type(None))) else redact(str(v))[:300]
    return out


def record(conn, publication_id, event_type, actor_type, actor_id=None, clock=utcnow, **meta):
    if actor_type not in ("HUMAN", "SYSTEM", "AI_ASSISTANT"):
        raise ValueError("bad actor_type")
    write(conn, "INSERT INTO pub_history(publication_id,ts,actor_type,actor_id,event_type,metadata_json) VALUES(?,?,?,?,?,?)",
          (publication_id, iso(clock()), actor_type, None if actor_id is None else str(actor_id), event_type,
           json.dumps(scrub(meta), sort_keys=True)))
