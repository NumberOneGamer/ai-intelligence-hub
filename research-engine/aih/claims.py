import json, re, datetime as dt
from .db import *

ALLOWED_TRANSITIONS = {
    "PROPOSED": {"VERIFIED", "DISPUTED", "UNKNOWN", "SUPERSEDED"},
    "UNKNOWN": {"PROPOSED", "SUPERSEDED"},
    "VERIFIED": {"EXPIRED", "DISPUTED", "SUPERSEDED"},
    "EXPIRED": {"VERIFIED", "SUPERSEDED", "DISPUTED"},
    "DISPUTED": {"PROPOSED", "VERIFIED", "SUPERSEDED"},
    "SUPERSEDED": set(),
}
REQUIRED_FACT_FIELDS = ["pricing_details", "free_plan_available", "key_features", "api_availability",
                        "privacy_notes", "availability_status", "open_source_status"]
# Phase 3 status names used in the brief map onto Phase 2 states (no new enums, see doc 04):
BRIEF_STATUS_MAP = {"VERIFIED": "VERIFIED", "PARTIALLY_VERIFIED": "PARTIALLY_VERIFIED", "UNVERIFIED": "UNVERIFIED",
                    "CONFLICTED": "DISPUTED", "OUTDATED": "EXPIRED", "UNAVAILABLE": "source INACCESSIBLE/BROKEN or availability_status SHUT_DOWN/UNKNOWN"}


def _norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def quote_in_text(quote, text):
    return bool(quote) and _norm(quote) in _norm(text or "")


def base_field(path):
    return path.split(".")[0].split("#")[0]


def _transition(c, claim_id, to, actor, note=None):
    row = c.execute("SELECT state FROM claim WHERE claim_id=?", (claim_id,)).fetchone()
    if not row: raise ValidationError("no such claim")
    if to not in ALLOWED_TRANSITIONS[row["state"]]:
        raise ValidationError(f"invalid transition {row['state']} -> {to}")
    c.execute("INSERT INTO verification_event(claim_id,from_state,to_state,actor,note,at) VALUES(?,?,?,?,?,?)",
              (claim_id, row["state"], to, actor, note, now()))
    return row["state"]


def propose_claim(c, tool_id, field_path, statement, value, source_id, quotes, proposed_by="AI_ASSISTANT", locator=None):
    """Create a PROPOSED claim backed by verbatim evidence. Rejects: unknown source, source that cannot support the
    field (doc 06 section 4), a quote that is not literally present in the stored source text, and R5 sources."""
    src = c.execute("SELECT * FROM source WHERE source_id=?", (source_id,)).fetchone()
    if not src or src["tool_id"] != tool_id: raise ValidationError("source does not belong to this tool")
    if src["verification_status"] != "CHECKED": raise ValidationError(f"source is {src['verification_status']}, not usable as evidence")
    if src["reliability"] == "R5": raise ValidationError("R5 sources are never evidence")
    bf = base_field(field_path)
    allowed = FIELD_ALLOWED_SOURCES.get(bf)
    if allowed is not None and src["source_type"] not in allowed:
        raise ValidationError(f"{src['source_type']} cannot support {bf}; allowed: {sorted(allowed)}")
    if not quotes: raise ValidationError("at least one verbatim quote is required")
    for q in quotes:
        if not quote_in_text(q, src["content_text"]):
            raise ValidationError(f"quote not found in stored source text: {q[:60]!r}")
    cid = next_id(c, "claim", "CLM-", 6)
    level = "E2" if src["reliability"] == "R1" else "E1"
    vol = FIELD_VOLATILITY.get(bf)
    t = now()
    c.execute("""INSERT INTO claim(claim_id,tool_id,field_path,statement,value_json,source_id,evidence_level,state,proposed_by,volatility,created_at,updated_at)
                 VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", (cid, tool_id, field_path, statement, json.dumps(value, sort_keys=True), source_id, level, "PROPOSED", proposed_by, vol, t, t))
    import hashlib
    for q in quotes:
        sha = hashlib.sha256(_norm(q).encode()).hexdigest()
        c.execute("INSERT OR IGNORE INTO evidence(source_id,excerpt,locator,excerpt_sha256,created_at) VALUES(?,?,?,?,?)", (source_id, q.strip()[:1200], locator, sha, t))
        eid = c.execute("SELECT evidence_id FROM evidence WHERE source_id=? AND excerpt_sha256=?", (source_id, sha)).fetchone()[0]
        c.execute("INSERT OR IGNORE INTO claim_evidence(claim_id,evidence_id,role) VALUES(?,?,'PRIMARY')", (cid, eid))
    c.execute("INSERT INTO verification_event(claim_id,from_state,to_state,actor,note,at) VALUES(?,?,?,?,?,?)", (cid, None, "PROPOSED", proposed_by, "created", t))
    audit(c, proposed_by, "claim.propose", "claim", cid, field=field_path, source=source_id)
    return cid


def record_unknown(c, tool_id, field_path, statement, source_id, actor="AI_ASSISTANT", note=""):
    """CL-4: 'we looked and the vendor does not say'. Needs the checked source but no quote."""
    src = c.execute("SELECT * FROM source WHERE source_id=? AND tool_id=?", (source_id, tool_id)).fetchone()
    if not src: raise ValidationError("source does not belong to this tool")
    cid = next_id(c, "claim", "CLM-", 6); t = now()
    c.execute("""INSERT INTO claim(claim_id,tool_id,field_path,statement,value_json,source_id,evidence_level,state,proposed_by,volatility,created_at,updated_at)
                 VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", (cid, tool_id, field_path, statement, json.dumps({"value": "UNKNOWN", "note": note}), source_id, "E1", "UNKNOWN", actor, FIELD_VOLATILITY.get(base_field(field_path)), t, t))
    c.execute("INSERT INTO verification_event(claim_id,from_state,to_state,actor,note,at) VALUES(?,?,?,?,?,?)", (cid, None, "UNKNOWN", actor, note, t))
    return cid


def add_corroboration(c, claim_id, source_id, quote, role="CORROBORATING"):
    import hashlib
    cl = c.execute("SELECT * FROM claim WHERE claim_id=?", (claim_id,)).fetchone()
    src = c.execute("SELECT * FROM source WHERE source_id=?", (source_id,)).fetchone()
    if not cl or not src or src["tool_id"] != cl["tool_id"]: raise ValidationError("claim/source mismatch")
    if not quote_in_text(quote, src["content_text"]): raise ValidationError("quote not found in stored source text")
    sha = hashlib.sha256(_norm(quote).encode()).hexdigest()
    c.execute("INSERT OR IGNORE INTO evidence(source_id,excerpt,excerpt_sha256,created_at) VALUES(?,?,?,?)", (source_id, quote.strip()[:1200], sha, now()))
    eid = c.execute("SELECT evidence_id FROM evidence WHERE source_id=? AND excerpt_sha256=?", (source_id, sha)).fetchone()[0]
    c.execute("INSERT OR REPLACE INTO claim_evidence(claim_id,evidence_id,role) VALUES(?,?,?)", (claim_id, eid, role))
    if role == "CONTRADICTING" and cl["state"] in ("PROPOSED", "VERIFIED", "EXPIRED"):
        _transition(c, claim_id, "DISPUTED", "system", "contradicting evidence added")
        c.execute("UPDATE claim SET state='DISPUTED', updated_at=? WHERE claim_id=?", (now(), claim_id))
        refresh_tool_status(c, cl["tool_id"])      # Phase 8 finding P8-F05: the tool status must not stay VERIFIED while a claim is DISPUTED


def verify_claim(c, claim_id, reviewer, attest_opened_source=False, note=None):
    """CL-1/CL-2: only a human reviewer who attests that they opened the source and saw the statement."""
    if not reviewer or not reviewer.startswith("human:") or "ai" == reviewer.split(":", 1)[1].strip().lower():
        raise ValidationError("reviewer must be a human identity written as 'human:<name>'")
    if not attest_opened_source:
        raise ValidationError("CL-2: reviewer must attest they opened the source and saw the statement")
    cl = c.execute("SELECT * FROM claim WHERE claim_id=?", (claim_id,)).fetchone()
    if not cl: raise ValidationError("no such claim")
    src = c.execute("SELECT * FROM source WHERE source_id=?", (cl["source_id"],)).fetchone()
    if src["verification_status"] != "CHECKED": raise ValidationError("source not CHECKED")
    if cl["evidence_level"] == "E0": raise ValidationError("E0 cannot be VERIFIED")
    if c.execute("SELECT 1 FROM claim_evidence WHERE claim_id=? AND role='CONTRADICTING'", (claim_id,)).fetchone():
        raise ValidationError("claim has contradicting evidence; resolve the dispute first")
    _transition(c, claim_id, "VERIFIED", reviewer, note)
    # one VERIFIED claim per field: the previous one is superseded (CL-3), its history is kept
    for old in c.execute("SELECT claim_id FROM claim WHERE tool_id=? AND field_path=? AND state='VERIFIED' AND claim_id<>?", (cl["tool_id"], cl["field_path"], claim_id)).fetchall():
        _transition(c, old[0], "SUPERSEDED", reviewer, f"superseded by {claim_id}")
        c.execute("UPDATE claim SET state='SUPERSEDED', updated_at=? WHERE claim_id=?", (now(), old[0]))
    t = dt.datetime.utcnow().replace(microsecond=0)
    days = VOLATILITY_DAYS[cl["volatility"] or "V2"]
    c.execute("UPDATE claim SET state='VERIFIED', verified_by=?, verified_at=?, expires_at=?, updated_at=? WHERE claim_id=?",
              (reviewer, t.isoformat() + "Z", (t + dt.timedelta(days=days)).isoformat() + "Z", now(), claim_id))
    audit(c, reviewer, "claim.verify", "claim", claim_id)
    refresh_tool_status(c, cl["tool_id"])


def dispute_claim(c, claim_id, actor, note):
    _transition(c, claim_id, "DISPUTED", actor, note)
    c.execute("UPDATE claim SET state='DISPUTED', updated_at=? WHERE claim_id=?", (now(), claim_id))
    audit(c, actor, "claim.dispute", "claim", claim_id, note=note)
    cl = c.execute("SELECT tool_id FROM claim WHERE claim_id=?", (claim_id,)).fetchone()
    refresh_tool_status(c, cl[0])


def expire_due(c, at=None):
    at = at or now()
    ids = [r[0] for r in c.execute("SELECT claim_id FROM claim WHERE state='VERIFIED' AND expires_at < ?", (at,))]
    tools = set()
    for cid in ids:
        _transition(c, cid, "EXPIRED", "system", "past expires_at")
        c.execute("UPDATE claim SET state='EXPIRED', updated_at=? WHERE claim_id=?", (now(), cid))
        tools.add(c.execute("SELECT tool_id FROM claim WHERE claim_id=?", (cid,)).fetchone()[0])
    for t in tools: refresh_tool_status(c, t)
    return ids


def derive_tool_status(c, tool_id):
    """Doc 02 section 5. Precedence DISPUTED > EXPIRED > PARTIALLY_VERIFIED > VERIFIED; UNVERIFIED if nothing verified."""
    rows = c.execute("SELECT field_path,state FROM claim WHERE tool_id=? AND state<>'SUPERSEDED'", (tool_id,)).fetchall()
    states = [r["state"] for r in rows]
    if "DISPUTED" in states: return "DISPUTED"
    if "EXPIRED" in states: return "EXPIRED"
    if "VERIFIED" not in states: return "UNVERIFIED"
    covered = {base_field(r["field_path"]): r["state"] for r in rows if r["state"] in ("VERIFIED", "UNKNOWN")}
    # UNKNOWN with a note counts as honestly answered (doc 02 section 5)
    if all(f in covered for f in REQUIRED_FACT_FIELDS) and not any(s == "PROPOSED" for s in states):
        return "VERIFIED"
    return "PARTIALLY_VERIFIED"


def refresh_tool_status(c, tool_id):
    st = derive_tool_status(c, tool_id)
    c.execute("UPDATE tool SET verification_status=?, updated_at=? WHERE tool_id=?", (st, now(), tool_id))
    return st


def research_confidence(c, tool_id, as_of=None):
    """Transparent, non-numeric research confidence (NOT the editorial rating). Factors are reported separately; the
    label follows fixed rules written in docs/03-ai-research-engine/04-claim-and-evidence-verification.md section 6."""
    rows = c.execute("""SELECT c.claim_id,c.field_path,c.state,s.reliability,s.accessed_at,s.source_id,s.source_type
                        FROM claim c JOIN source s USING(source_id) WHERE c.tool_id=? AND c.state<>'SUPERSEDED'""", (tool_id,)).fetchall()
    real = [r for r in rows if r["state"] != "UNKNOWN"]
    fields_with_claim = {base_field(r["field_path"]) for r in real}
    missing = [f for f in REQUIRED_FACT_FIELDS if f not in fields_with_claim]
    authority = (sum(1 for r in real if r["reliability"] == "R1") / len(real)) if real else 0.0
    as_of = as_of or dt.datetime.utcnow()
    ages = []
    for r in real:
        try: ages.append((as_of - dt.datetime.strptime(r["accessed_at"], "%Y-%m-%dT%H:%M:%SZ")).days)
        except ValueError: pass
    oldest = max(ages) if ages else None
    distinct_src = {}
    for r in real: distinct_src.setdefault(base_field(r["field_path"]), set()).add(r["source_id"])
    corroborated = sum(1 for v in distinct_src.values() if len(v) >= 2)
    conflicts = sum(1 for r in rows if r["state"] == "DISPUTED")
    completeness = 1 - len(missing) / len(REQUIRED_FACT_FIELDS)
    if conflicts or not real: label = "LOW"
    elif completeness >= 0.85 and authority >= 0.8 and oldest is not None and oldest <= 30: label = "HIGH"
    elif completeness >= 0.5 and authority >= 0.6: label = "MEDIUM"
    else: label = "LOW"
    return {"label": label, "source_authority_r1_share": round(authority, 2), "completeness": round(completeness, 2),
            "oldest_source_age_days": oldest, "fields_with_2plus_sources": corroborated, "open_conflicts": conflicts,
            "missing_required_fields": missing,
            "note": "Research confidence only. It is not an editorial rating and not a probability."}
