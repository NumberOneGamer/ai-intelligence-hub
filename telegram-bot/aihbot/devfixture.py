"""DEVELOPMENT / TEST FIXTURE ONLY. Builds clearly fake, clearly named records through the real research engine API so the
bot can be exercised end to end. It must never be loaded into the real research database. Tool names start with 'Fixture'.
Verification is done by the identity 'human:test-fixture' so the engine's own rules (quote must exist in the source text,
human reviewer, attestation) are exercised, but NO REAL RESEARCH IS BEING VERIFIED."""
import json, time
from ._engine import ENGINE_DIR  # noqa: F401
from aih import db as engdb, sources, claims

REVIEWER = "human:test-fixture"
SRC_TEXT = ("Fixture {n} is a placeholder product used only in automated tests. Fixture {n} has a free plan at $0 per month. "
            "Fixture {n} supports exports. Fixture {n} limits free users to 10 requests per day.")


def _tool(c, name, cat, model, pstate="VERIFIED", editorial="APPROVED", illustrative=0, tags=(), featured=False, extra=None):
    rec = {"name": name, "official_website_url": f"https://{name.lower().replace(' ', '-')}.example.com/", "developer_name": "Fixture Inc",
           "primary_category": cat, "product_type": "WEB_APP", "pricing_model": model, "free_plan_available": "true", "trial_available": "UNKNOWN",
           "open_source_status": "OPEN_SOURCE" if model.startswith("OPEN") else "PROPRIETARY", "api_availability": "UNKNOWN",
           "availability_status": "GENERALLY_AVAILABLE", "tags": [f"use:{t}" for t in tags], "aliases": [], "featured": featured}
    if model.startswith("OPEN"):
        rec["licence_spdx"] = "MIT"
    rec.update(extra or {})
    tid = engdb.add_tool(c, rec)
    sid = sources.add_source(c, tid, rec["official_website_url"] + "pricing", "OFFICIAL_PRICING", "Fixture Inc", content_text=SRC_TEXT.format(n=name))
    did = sources.add_source(c, tid, rec["official_website_url"] + "docs", "OFFICIAL_DOCS", "Fixture Inc", content_text=SRC_TEXT.format(n=name))
    wid = sources.add_source(c, tid, rec["official_website_url"], "OFFICIAL_WEBSITE", "Fixture Inc", content_text=SRC_TEXT.format(n=name))
    specs = [("description", sid if False else wid, f"{name} is a placeholder product used only in automated tests.", f"{name} is a placeholder product used only in automated tests"),
             ("free_plan_available", sid, f"{name} has a free plan at $0 per month.", f"{name} has a free plan at $0 per month"),
             ("pricing_details.free", sid, f"{name} lists a free plan at $0 per month.", f"{name} has a free plan at $0 per month"),
             ("key_features", did, f"{name} supports exports.", f"{name} supports exports"),
             ("free_plan_limitations", sid, f"{name} limits free users to 10 requests per day.", f"{name} limits free users to 10 requests per day")]
    ids = []
    for field, src, stmt, quote in specs:
        cid = claims.propose_claim(c, tid, field, stmt, {"v": stmt}, src, [quote])
        ids.append(cid)
        if pstate == "VERIFIED":
            claims.verify_claim(c, cid, REVIEWER, attest_opened_source=True)
        elif pstate == "DISPUTED":
            claims.dispute_claim(c, cid, REVIEWER, "fixture dispute")
    c.execute("UPDATE tool SET editorial_status=?, is_illustrative=? WHERE tool_id=?", (editorial, illustrative, tid))
    claims.refresh_tool_status(c, tid)
    return tid


def _wf(c, wid, slug, title, tool_ids, access="PUBLIC", editorial="APPROVED", ver="PARTIALLY_VERIFIED", tested=None, cat="writing", illustrative=0):
    t = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    c.execute("""INSERT INTO workflow(workflow_id,slug,title,summary,problem_solved,audiences_json,primary_category,difficulty,expected_outcome,
                 estimated_minutes_min,estimated_minutes_max,time_basis,cost_status,cost_notes,limitations_json,tested_at,verification_status,
                 editorial_status,access_level,is_illustrative,updated_at)
                 VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (wid, slug, title, f"Fixture summary for {title}.", "Fixture problem statement for tests only.", json.dumps(["FREELANCER"]), cat, "BEGINNER",
               "A fixture outcome you can check.", 20, 40, "ESTIMATE", "FREE_POSSIBLE", None, json.dumps(["Fixture limitation."]), tested, ver, editorial, access, illustrative, t))
    for i, tid in enumerate(tool_ids):
        c.execute("INSERT INTO workflow_tool(workflow_id,tool_id,role) VALUES(?,?,?)", (wid, tid, "REQUIRED"))
    for pos in (1, 2, 3):
        marker = "PREMIUM-SECRET-STEP" if access == "PREMIUM" else "public step"
        c.execute("INSERT INTO workflow_step(workflow_id,position,title,instruction,tool_id,expected_result) VALUES(?,?,?,?,?,?)",
                  (wid, pos, f"Do step {pos}", f"Instruction {pos}: {marker}.", tool_ids[0], f"Result {pos} visible."))


def build_fixture(c):
    t = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    a = _tool(c, "Fixture Writer", "writing", "FREEMIUM", tags=("write-ad-copy",), featured=True,
              extra={"subcategory": "marketing-copy", "editorial_rating": {"score": 4.0, "rated_at": "2026-11-20T00:00:00Z"}})
    b = _tool(c, "Fixture Painter", "image-generation", "OPEN_SOURCE_FREE", tags=("make-images",))
    k = _tool(c, "Fixture Coder", "coding-development", "FREE", tags=("write-code",))
    p = _tool(c, "Fixture Proposed", "writing", "FREEMIUM", pstate="PROPOSED")           # claims never verified
    d = _tool(c, "Fixture Disputed", "writing", "FREEMIUM", pstate="DISPUTED")
    u = _tool(c, "Fixture Unapproved", "writing", "FREEMIUM", editorial="RESEARCHING")
    i = _tool(c, "Fixture Illustrative", "writing", "FREEMIUM", illustrative=1)
    _wf(c, "WF-0001", "fixture-public-flow", "Fixture public workflow for writers", [a])
    _wf(c, "WF-0002", "fixture-premium-flow", "Fixture premium workflow for painters", [b], access="PREMIUM", cat="image-generation", tested=t)
    _wf(c, "WF-0003", "fixture-hidden-flow", "Fixture hidden workflow needs proposed tool", [p])
    _wf(c, "WF-0004", "fixture-draft-flow", "Fixture draft workflow not approved yet", [a], editorial="DRAFT")
    c.execute("INSERT INTO resource(resource_id,title,kind,summary,url,source_note,verification_status,verified_at,editorial_status,access_level,is_illustrative,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
              ("RS-1", "Fixture free learning guide", "LEARNING", "A fixture learning resource for tests.", "https://learn.example.com/guide", "Fixture source", "VERIFIED", t, "APPROVED", "PUBLIC", 0, t))
    c.execute("INSERT INTO resource(resource_id,title,kind,summary,url,source_note,verification_status,verified_at,editorial_status,access_level,is_illustrative,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
              ("RS-2", "Fixture premium-only resource", "TEMPLATE", "Should never show in the free list.", "https://learn.example.com/p", "Fixture source", "VERIFIED", t, "APPROVED", "PREMIUM", 0, t))
    c.execute("INSERT INTO premium_preview(preview_id,title,kind,teaser,editorial_status,is_illustrative,updated_at) VALUES(?,?,?,?,?,?,?)",
              ("PV-1", "Fixture sample comparison", "EXAMPLE_COMPARISON", "A fixture teaser describing what a premium comparison contains.", "APPROVED", 0, t))
    c.commit()
    return {"writer": a, "painter": b, "coder": k, "proposed": p, "disputed": d, "unapproved": u, "illustrative": i}


if __name__ == "__main__":      # python -m aihbot.devfixture <new-db-path>   (development only)
    import os, sys
    from .store import open_db
    from .config import DEFAULT_DB
    if os.environ.get("AIH_ENV") != "development" or len(sys.argv) != 2 or os.path.abspath(sys.argv[1]) == os.path.abspath(DEFAULT_DB) or os.path.exists(sys.argv[1]):
        sys.exit("refused: needs AIH_ENV=development, a NEW db path, and never the research database")
    conn = open_db(sys.argv[1]); build_fixture(conn); print("fixture database created (fake data, development only):", sys.argv[1])
