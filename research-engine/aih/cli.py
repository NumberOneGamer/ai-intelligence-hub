"""Operator CLI. Usage: python -m aih.cli --db research.db <command> ...   (see docs/03-ai-research-engine/06)."""
import argparse, json, sys, os
from .db import *
from . import sources, dedupe, claims, extraction, drafts
from .urlsafe import SafeFetcher, UnsafeURL
from .llm import NullProvider, OpenAICompatibleProvider, ProviderError

OPERATOR = os.environ.get("AIH_OPERATOR", "operator")


def provider():
    try:
        return OpenAICompatibleProvider()
    except ProviderError:
        return NullProvider()


def main(argv=None):
    p = argparse.ArgumentParser(prog="aih"); p.add_argument("--db", default=os.environ.get("AIH_DB", "research.db"))
    sp = p.add_subparsers(dest="cmd", required=True)
    a = sp.add_parser("candidate-add"); a.add_argument("name"); a.add_argument("--url")
    a = sp.add_parser("tool-add"); a.add_argument("json_file")
    a = sp.add_parser("session-start"); a.add_argument("tool_id"); a.add_argument("--ai", action="store_true")
    a = sp.add_parser("collect"); a.add_argument("tool_id"); a.add_argument("url"); a.add_argument("--type", required=True); a.add_argument("--publisher", required=True)
    a = sp.add_parser("extract-manual"); a.add_argument("session_id", type=int); a.add_argument("source_id"); a.add_argument("json_file")
    a = sp.add_parser("extract-ai"); a.add_argument("session_id", type=int); a.add_argument("source_id")
    a = sp.add_parser("claims"); a.add_argument("tool_id"); a.add_argument("--state")
    a = sp.add_parser("claim-show"); a.add_argument("claim_id")
    a = sp.add_parser("mark-review"); a.add_argument("claim_id"); a.add_argument("note")
    a = sp.add_parser("verify"); a.add_argument("claim_id"); a.add_argument("--reviewer", required=True); a.add_argument("--i-opened-the-source", action="store_true"); a.add_argument("--note")
    a = sp.add_parser("dispute"); a.add_argument("claim_id"); a.add_argument("note")
    a = sp.add_parser("draft"); a.add_argument("template"); a.add_argument("tool_ids", nargs="+")
    a = sp.add_parser("history"); a.add_argument("tool_id")
    a = sp.add_parser("export"); a.add_argument("tool_id")
    a = sp.add_parser("expire-sweep")
    a = sp.add_parser("confidence"); a.add_argument("tool_id")
    args = p.parse_args(argv)
    c = connect(args.db)
    try:
        with c:
            out = run(c, args)
    except (ValidationError, UnsafeURL) as e:
        print(f"error: {e}", file=sys.stderr); return 2
    if out is not None: print(json.dumps(out, indent=2, default=str) if not isinstance(out, str) else out)
    return 0


def run(c, a):
    if a.cmd == "candidate-add":
        st, dup, why = dedupe.check_candidate(c, a.name, a.url)
        c.execute("INSERT INTO candidate(input_name,input_url,normalized_name,normalized_domain,discovery_status,duplicate_of,reason,created_at) VALUES(?,?,?,?,?,?,?,?)",
                  (a.name, a.url, dedupe.normalize_name(a.name), dedupe.domain_of(a.url) if a.url else None, st, dup, why, now()))
        return {"discovery_status": st, "duplicate_of": dup, "reason": why}
    if a.cmd == "tool-add": return {"tool_id": add_tool(c, json.load(open(a.json_file)), OPERATOR)}
    if a.cmd == "session-start":
        cur = c.execute("INSERT INTO research_session(tool_id,started_at,status,operator,mode) VALUES(?,?,?,?,?)", (a.tool_id, now(), "OPEN", OPERATOR, "AI_ASSISTED" if a.ai else "MANUAL"))
        return {"session_id": cur.lastrowid}
    if a.cmd == "collect": return {"source_id": sources.collect(c, a.tool_id, a.url, a.type, a.publisher, SafeFetcher(), OPERATOR)}
    if a.cmd == "extract-manual": return {"claims": extraction.import_manual_extraction(c, a.session_id, a.source_id, json.load(open(a.json_file)), "human:" + OPERATOR)}
    if a.cmd == "extract-ai": return extraction.run_ai_extraction(c, a.session_id, a.source_id, provider())
    if a.cmd == "claims":
        q = "SELECT claim_id,field_path,state,statement,source_id FROM claim WHERE tool_id=?" + (" AND state=?" if a.state else "")
        return [dict(r) for r in c.execute(q, (a.tool_id, a.state) if a.state else (a.tool_id,))]
    if a.cmd == "claim-show":
        cl = dict(c.execute("SELECT * FROM claim WHERE claim_id=?", (a.claim_id,)).fetchone())
        cl["evidence"] = [dict(r) for r in c.execute("SELECT ce.role,e.excerpt,s.url,s.accessed_at,s.source_type FROM claim_evidence ce JOIN evidence e USING(evidence_id) JOIN source s USING(source_id) WHERE ce.claim_id=?", (a.claim_id,))]
        cl["events"] = [dict(r) for r in c.execute("SELECT from_state,to_state,actor,note,at FROM verification_event WHERE claim_id=? ORDER BY event_id", (a.claim_id,))]
        return cl
    if a.cmd == "mark-review":
        audit(c, OPERATOR, "claim.needs_manual_verification", "claim", a.claim_id, note=a.note); return "marked"
    if a.cmd == "verify":
        claims.verify_claim(c, a.claim_id, a.reviewer, a.i_opened_the_source, a.note); return "verified"
    if a.cmd == "dispute": claims.dispute_claim(c, a.claim_id, "human:" + OPERATOR, a.note); return "disputed"
    if a.cmd == "draft":
        did, text, missing = drafts.build(c, a.template, a.tool_ids, "engine:rules", OPERATOR); return text
    if a.cmd == "history":
        return {"sessions": [dict(r) for r in c.execute("SELECT * FROM research_session WHERE tool_id=?", (a.tool_id,))],
                "audit": [dict(r) for r in c.execute("SELECT ts,actor,action,subject_id FROM audit_event WHERE detail_json LIKE ? OR subject_id=? ORDER BY audit_id", (f"%{a.tool_id}%", a.tool_id))]}
    if a.cmd == "export": return export_tool(c, a.tool_id)
    if a.cmd == "expire-sweep": return {"expired": claims.expire_due(c)}
    if a.cmd == "confidence": return claims.research_confidence(c, a.tool_id)


def export_tool(c, tool_id):
    t = c.execute("SELECT * FROM tool WHERE tool_id=?", (tool_id,)).fetchone()
    if not t: raise ValidationError("no such tool")
    rec = dict(t); rec["record"] = json.loads(rec.pop("record_json")); rec["aliases"] = json.loads(rec.pop("aliases_json"))
    rec["claims"] = []
    for r in c.execute("SELECT * FROM claim WHERE tool_id=? ORDER BY claim_id", (tool_id,)):
        d = dict(r); d["value"] = json.loads(d.pop("value_json"))
        d["evidence"] = [dict(e) for e in c.execute("SELECT ce.role,e.excerpt,e.source_id FROM claim_evidence ce JOIN evidence e USING(evidence_id) WHERE ce.claim_id=?", (r["claim_id"],))]
        rec["claims"].append(d)
    rec["sources"] = [dict(r) for r in c.execute("SELECT source_id,url,final_url,source_type,publisher,accessed_at,http_status,reliability,verification_status,content_hash,notes FROM source WHERE tool_id=? ORDER BY source_id", (tool_id,))]
    rec["research_confidence"] = claims.research_confidence(c, tool_id)
    return rec


if __name__ == "__main__":
    sys.exit(main())
