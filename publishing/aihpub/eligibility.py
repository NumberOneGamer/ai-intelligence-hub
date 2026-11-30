"""Publication eligibility against the Phase 3 research engine and Phase 4 content tables (brief section 4.1).
Nothing enters the pipeline unless its subject records pass evidence and editorial checks. PROPOSED, UNKNOWN and
DISPUTED claims are never treated as verified. If nothing qualifies the queue is honestly empty, never padded."""
import json
from ._deps import ENGINE_DIR, BOT_DIR  # noqa: F401
from aihbot.timeutil import iso

ELIGIBLE_EDITORIAL = ("APPROVED", "PUBLISHED")
ELIGIBLE_VERIFICATION = ("VERIFIED", "PARTIALLY_VERIFIED")
CRITICAL_FIELDS = ("pricing_details", "free_plan_available", "availability_status")

# Which subject kinds each content type needs. "tools" = Phase 3 tool records, "workflows" = Phase 4 workflow records.
SUBJECT_RULES = {
    "TOOL_DISCOVERY": {"tools": (1, 8), "workflows": (0, 4)},
    "PRACTICAL_WORKFLOW": {"tools": (0, 8), "workflows": (1, 4)},
    "TOOL_COMPARISON": {"tools": (2, 6), "workflows": (0, 2)},
    "AI_PRODUCT_UPDATE": {"tools": (1, 4), "workflows": (0, 2)},
    "FREE_RESOURCE": {"tools": (1, 8), "workflows": (0, 2)},
    "TUTORIAL": {"tools": (0, 8), "workflows": (1, 4)},
    "WEEKLY_DIGEST": {"tools": (1, 12), "workflows": (0, 6)},
    "PREMIUM_RESEARCH_BRIEF": {"tools": (1, 12), "workflows": (0, 6)},
}


def parse_subjects(subject_json):
    try:
        s = json.loads(subject_json)
    except (TypeError, ValueError):
        return {"tool_ids": [], "workflow_ids": []}
    if not isinstance(s, dict):
        return {"tool_ids": [], "workflow_ids": []}
    tools = [t for t in s.get("tool_ids", []) if isinstance(t, str)]
    wfs = [w for w in s.get("workflow_ids", []) if isinstance(w, str)]
    return {"tool_ids": tools, "workflow_ids": wfs}


def tool_issues(conn, tool_id, now):
    """Why a tool record may not be published about. Empty list = eligible."""
    r = conn.execute("SELECT * FROM tool WHERE tool_id=?", (tool_id,)).fetchone()
    if r is None:
        return [f"tool {tool_id}: record does not exist"]
    issues = []
    if r["is_illustrative"]:
        issues.append(f"tool {tool_id}: illustrative fixture, never publishable")
    if r["editorial_status"] not in ELIGIBLE_EDITORIAL:
        issues.append(f"tool {tool_id}: editorial status {r['editorial_status']}, editorial review incomplete")
    if r["verification_status"] not in ELIGIBLE_VERIFICATION:
        issues.append(f"tool {tool_id}: verification status {r['verification_status']}")
    t = iso(now)
    claims = conn.execute("SELECT field_path, state, expires_at FROM claim WHERE tool_id=? AND state IN ('VERIFIED','DISPUTED')",
                          (tool_id,)).fetchall()
    def fresh(base):
        return [c for c in claims if c["state"] == "VERIFIED" and c["field_path"].split(".")[0].split("#")[0] == base
                and c["expires_at"] and c["expires_at"] > t]
    if not fresh("description"):
        issues.append(f"tool {tool_id}: no VERIFIED unexpired description claim (required evidence)")
    if not (fresh("pricing_details") or fresh("free_plan_available")):
        issues.append(f"tool {tool_id}: no VERIFIED unexpired pricing claim (pricing claims need sufficient current evidence)")
    for c in claims:
        if c["state"] == "DISPUTED" and c["field_path"].split(".")[0].split("#")[0] in CRITICAL_FIELDS:
            issues.append(f"tool {tool_id}: unresolved critical DISPUTED claim on {c['field_path']}")
    return issues


def workflow_issues(conn, workflow_id, now):
    r = conn.execute("SELECT * FROM workflow WHERE workflow_id=?", (workflow_id,)).fetchone()
    if r is None:
        return [f"workflow {workflow_id}: record does not exist"]
    issues = []
    if r["is_illustrative"]:
        issues.append(f"workflow {workflow_id}: illustrative fixture, never publishable")
    if r["editorial_status"] not in ELIGIBLE_EDITORIAL:
        issues.append(f"workflow {workflow_id}: editorial status {r['editorial_status']}, editorial review incomplete")
    if r["verification_status"] not in ELIGIBLE_VERIFICATION:
        issues.append(f"workflow {workflow_id}: verification status {r['verification_status']}")
    req = [x[0] for x in conn.execute("SELECT tool_id FROM workflow_tool WHERE workflow_id=? AND role='REQUIRED'", (workflow_id,))]
    for tid in req:
        issues.extend(tool_issues(conn, tid, now))
    return issues


def evaluate(conn, content_type, subject_json, now):
    """All eligibility issues for a publication. Empty list = the content may enter the pipeline."""
    if content_type not in SUBJECT_RULES:
        return [f"unknown content type {content_type!r}"]
    rules, s, issues = SUBJECT_RULES[content_type], parse_subjects(subject_json), []
    for kind, ids in (("tools", s["tool_ids"]), ("workflows", s["workflow_ids"])):
        lo, hi = rules[kind]
        if not lo <= len(ids) <= hi:
            issues.append(f"{content_type}: needs {lo}-{hi} {kind}, has {len(ids)}")
    if len(set(s["tool_ids"])) != len(s["tool_ids"]) or len(set(s["workflow_ids"])) != len(s["workflow_ids"]):
        issues.append("duplicate subject references")
    for tid in s["tool_ids"]:
        issues.extend(tool_issues(conn, tid, now))
    for wid in s["workflow_ids"]:
        issues.extend(workflow_issues(conn, wid, now))
    return issues


def eligible_subjects(conn, now):
    """The honest publication queue: tool and workflow records that currently pass every check. May be empty."""
    tools = [r["tool_id"] for r in conn.execute("SELECT tool_id FROM tool ORDER BY tool_id")
             if not tool_issues(conn, r["tool_id"], now)]
    workflows = [r["workflow_id"] for r in conn.execute("SELECT workflow_id FROM workflow ORDER BY workflow_id")
                 if not workflow_issues(conn, r["workflow_id"], now)]
    return {"tool_ids": tools, "workflow_ids": workflows}
