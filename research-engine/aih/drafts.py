"""Draft generation from structured, source-backed data. Deterministic (no LLM needed). Drafts are never published and
never approved by the engine: status is fixed to DRAFT_UNPUBLISHED by a CHECK constraint. Each fact is tagged with its
claim id and state; missing facts are listed, not filled."""
import json
from .db import *
from .claims import base_field

TEMPLATES = {  # required section labels per Phase 2 doc 08 (templates 1-9)
    "TOOL_DISCOVERY": ["Task", "What it is", "For", "Cost", "Limit", "Official site"],
    "FULL_TOOL_REVIEW": ["Problem", "What it is", "For", "Cost", "Limitations", "How to apply", "Alternatives", "Evidence", "Editorial view"],
    "TOOL_COMPARISON": ["Question", "Tools compared", "Cost comparison", "Limitations", "When to pick which", "Evidence"],
    "WORKFLOW_TUTORIAL": ["Problem", "Audience", "Tools and accounts", "Steps", "Time and cost", "Limitations", "Alternatives", "Test status"],
    "WEEKLY_DIGEST": ["Tools researched", "Pricing notes", "Items needing verification"],
    "PRODUCT_UPDATE": ["What changed", "Source and date", "Why it matters", "Official site"],
    "FREE_RESOURCE": ["Task", "What it is", "Free terms", "Limit", "Official site"],
    "PRICING_CHANGE_ALERT": ["What changed", "Old price and date", "New price and date", "Source", "Who is affected"],
    "PREMIUM_RECOMMENDATION": ["Problem", "Recommendation", "Cost", "Limitations", "How to apply", "Alternatives", "Evaluation"],
}


def _facts(c, tool_id):
    out = {}
    for r in c.execute("""SELECT c.claim_id,c.field_path,c.statement,c.state,c.value_json,s.url,s.accessed_at,s.source_type
                          FROM claim c JOIN source s USING(source_id) WHERE c.tool_id=? AND c.state<>'SUPERSEDED' ORDER BY c.claim_id""", (tool_id,)):
        out.setdefault(base_field(r["field_path"]), []).append(dict(r))
    return out


def _fmt(cl):
    return f"{cl['statement']} [{cl['claim_id']} {cl['state']}; {cl['source_type']} {cl['url']} accessed {cl['accessed_at'][:10]}]"


class Ctx:
    def __init__(self, c, tool_id):
        self.t = c.execute("SELECT * FROM tool WHERE tool_id=?", (tool_id,)).fetchone()
        self.rec = json.loads(self.t["record_json"]); self.f = _facts(c, tool_id); self.missing = []; self.used = set()

    def line(self, field, label=None, required=True):
        cls = self.f.get(field, [])
        if not cls:
            if required: self.missing.append(field)
            return f"MISSING ({label or field}): no source-backed claim recorded."
        for x in cls: self.used.add(x["claim_id"])
        return " ".join(_fmt(x) for x in cls)


def _section(label, text):
    return f"**{label}:** {text}\n"


def build(c, template, tool_ids, author="engine:rules", actor="operator"):
    if template not in TEMPLATES: raise ValidationError("unknown template")
    if template == "TOOL_COMPARISON" and len(tool_ids) < 2: raise ValidationError("comparison needs 2+ tools")
    ctxs = [Ctx(c, t) for t in tool_ids]
    first = ctxs[0]
    hdr = [f"<!-- header: template={template} subjects={','.join(tool_ids)} status=DRAFT_UNPUBLISHED authored_by={author} -->",
           "> DRAFT. Not approved, not published. Every fact carries its claim id and state; only VERIFIED claims may be used in an approved post (Phase 2 doc 08 rule 1)."]
    body = []
    t = first.t
    def S(label, text): body.append(_section(label, text))
    if template in ("TOOL_DISCOVERY", "FREE_RESOURCE", "FULL_TOOL_REVIEW", "PREMIUM_RECOMMENDATION", "WORKFLOW_TUTORIAL"):
        S("Task" if template in ("TOOL_DISCOVERY", "FREE_RESOURCE") else "Problem", first.rec.get("use_case_summary") or "MISSING: use case not recorded.")
        if not first.rec.get("use_case_summary"): first.missing.append("use_case_summary")
    if template in ("TOOL_DISCOVERY", "FREE_RESOURCE", "FULL_TOOL_REVIEW"):
        S("What it is", first.line("description", "description"))
        S("For", ", ".join(first.rec.get("target_audiences", [])) or "MISSING")
    if template in ("TOOL_DISCOVERY", "FULL_TOOL_REVIEW", "PREMIUM_RECOMMENDATION"):
        S("Cost", first.line("pricing_details", "pricing"))
    if template == "FREE_RESOURCE":
        S("Free terms", first.line("free_plan_available", "free plan") + " " + first.line("free_plan_limitations", "free limits", False))
    if template in ("TOOL_DISCOVERY", "FREE_RESOURCE"):
        S("Limit", first.line("free_plan_limitations", "limit"))
        S("Official site", t["official_website_url"])
    if template in ("FULL_TOOL_REVIEW", "PREMIUM_RECOMMENDATION"):
        S("Limitations", first.line("free_plan_limitations", "limitations"))
        S("How to apply", "MISSING: needs a tested workflow (no hands-on test recorded)."); first.missing.append("how_to_apply")
        S("Alternatives", ", ".join(first.rec.get("alternatives", [])) or "MISSING: alternatives not researched."); 
        if not first.rec.get("alternatives"): first.missing.append("alternatives")
    if template == "FULL_TOOL_REVIEW":
        S("Evidence", "\n".join(f"- {_fmt(x)}" for v in first.f.values() for x in v) or "none")
        S("Editorial view", "NOT WRITTEN: needs an approved evaluation (Phase 2 rule E-1). No evaluation exists."); first.missing.append("editorial_evaluation")
    if template == "PREMIUM_RECOMMENDATION":
        S("Recommendation", "NOT AVAILABLE: no approved evaluation exists, so no recommendation can be made."); first.missing.append("editorial_evaluation")
        S("Evaluation", "NOT PERFORMED")
    if template == "TOOL_COMPARISON":
        S("Question", "MISSING: editor to state the comparison question.")
        S("Tools compared", ", ".join(x.t["name"] for x in ctxs))
        S("Cost comparison", "\n".join(f"- {x.t['name']}: {x.line('pricing_details', 'pricing')}" for x in ctxs))
        S("Limitations", "\n".join(f"- {x.t['name']}: {x.line('free_plan_limitations', 'limits', False)}" for x in ctxs))
        S("When to pick which", "NOT WRITTEN: editorial judgement, needs evaluations."); first.missing.append("editorial_evaluation")
        S("Evidence", "claims referenced inline")
    if template == "WORKFLOW_TUTORIAL":
        S("Audience", "MISSING"); S("Tools and accounts", ", ".join(x.t["name"] for x in ctxs))
        S("Steps", "See workflow record; steps are UNTESTED unless the record says otherwise.")
        S("Time and cost", "MISSING: estimates must be labelled estimates."); S("Limitations", "MISSING"); S("Alternatives", "MISSING"); S("Test status", "NOT PERFORMED (no hands-on test recorded).")
        first.missing += ["audience", "time_and_cost", "test_record"]
    if template == "WEEKLY_DIGEST":
        S("Tools researched", "\n".join(f"- {x.t['name']} ({x.t['tool_id']}), verification {c.execute('SELECT verification_status FROM tool WHERE tool_id=?', (x.t['tool_id'],)).fetchone()[0]}" for x in ctxs))
        S("Pricing notes", "\n".join(f"- {x.t['name']}: {x.line('pricing_details', 'pricing', False)}" for x in ctxs))
        S("Items needing verification", "all PROPOSED claims listed above")
    if template == "PRODUCT_UPDATE":
        S("What changed", "MISSING: no official changelog claim recorded."); S("Source and date", "MISSING"); S("Why it matters", "NOT WRITTEN")
        S("Official site", t["official_website_url"]); first.missing += ["changelog_claim"]
    if template == "PRICING_CHANGE_ALERT":
        S("What changed", "BLOCKED: needs two dated pricing claims for the same plan (one SUPERSEDED, one current). Only one snapshot exists."); first.missing.append("second_pricing_snapshot")
        for l in ("Old price and date", "New price and date", "Source", "Who is affected"): S(l, "MISSING")
    missing = sorted({m for x in ctxs for m in x.missing})
    body.append(f"\n**Missing facts:** {', '.join(missing) if missing else 'none'}")
    text = "\n".join(hdr) + "\n\n" + "\n".join(body)
    used = sorted({u for x in ctxs for u in x.used})
    ver = c.execute("SELECT COALESCE(MAX(version),0)+1 FROM draft_version WHERE tool_id=? AND template=?", (tool_ids[0], template)).fetchone()[0]
    cur = c.execute("""INSERT INTO draft_version(tool_id,template,version,authored_by,body_md,missing_facts_json,tool_record_version,created_at) VALUES(?,?,?,?,?,?,?,?)""",
                    (tool_ids[0], template, ver, author, text, json.dumps(missing), t["record_version"], now()))
    did = cur.lastrowid
    for cid in used:
        st = c.execute("SELECT state FROM claim WHERE claim_id=?", (cid,)).fetchone()[0]
        c.execute("INSERT INTO draft_claim_use VALUES(?,?,?)", (did, cid, st))
    audit(c, actor, "draft.create", "draft", str(did), template=template, version=ver)
    return did, text, missing


def validate_draft(template, text):
    """Template completeness check: every required section label from Phase 2 doc 08 is present."""
    return [s for s in TEMPLATES[template] if f"**{s}:**" not in text]
