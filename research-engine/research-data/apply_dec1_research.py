"""Dec 1 2026 research refresh (applied once). Adds PROPOSED/UNKNOWN claims with verbatim official quotes to the JSON exports.
Nothing here sets VERIFIED. Only a human can (README rule). Tools stay RESEARCHING."""
import json, glob, re, datetime as dt, sys
NOW = "2026-12-01T02:08:00Z"; ACC = "2026-12-01T02:05:00Z"
REQ = ["pricing_details", "free_plan_available", "key_features", "api_availability", "privacy_notes", "availability_status", "open_source_status"]
VOL = {"pricing_details": "V1", "free_plan_available": "V1", "key_features": "V2", "api_availability": "V2", "privacy_notes": "V3", "availability_status": "V2", "open_source_status": "V3"}
patch = json.load(open(sys.argv[1]))
tools = {}
for f in glob.glob("research-data/tools/*.json"):
    d = json.load(open(f)); tools[d["slug"]] = (f, d)
mx_src = max(int(s["source_id"][4:]) for _, d in tools.values() for s in d["sources"])
mx_clm = max(int(c["claim_id"][4:]) for _, d in tools.values() for c in d["claims"])
srcmap = {}
def base(p): return p.split(".")[0]
for it in patch["items"]:
    f, d = tools[it["slug"]]
    key = (it["slug"], it["file"])
    if key not in srcmap:
        s = patch["sources"][it["file"]]; mx_src += 1
        sid = "SRC-%04d" % mx_src
        d["sources"].append({"source_id": sid, "url": s["url"], "final_url": s["url"], "source_type": s["type"], "publisher": s["publisher"],
            "accessed_at": ACC, "http_status": None, "reliability": "R1", "verification_status": "CHECKED", "content_hash": s["hash"],
            "notes": "Fetched 2026-12-01 with the platform web_fetch tool (Markdown text, HTTP status not reported)."})
        srcmap[key] = sid
    sid = srcmap[key]; mx_clm += 1
    unk = it["quotes"] is None
    old = [c for c in d["claims"] if base(c["field_path"]) == it["field"] and c["state"] == "UNKNOWN" and not unk]
    cl = {"claim_id": "CLM-%06d" % mx_clm, "tool_id": d["tool_id"], "field_path": it["field"], "statement": it["statement"], "source_id": sid,
          "evidence_level": "E1" if unk else "E2", "state": "UNKNOWN" if unk else "PROPOSED", "proposed_by": "AI_ASSISTANT",
          "verified_by": None, "verified_at": None, "expires_at": None, "volatility": VOL[it["field"]],
          "supersedes_id": old[0]["claim_id"] if old else None, "created_at": NOW, "updated_at": NOW,
          "value": {"value": "UNKNOWN", "note": it["value"]} if unk else it["value"],
          "evidence": [] if unk else [{"role": "PRIMARY", "excerpt": q, "source_id": sid} for q in it["quotes"]]}
    for o in old: o["state"] = "SUPERSEDED"; o["updated_at"] = NOW
    d["claims"].append(cl)
for slug, (f, d) in tools.items():
    live = [c for c in d["claims"] if c["state"] != "SUPERSEDED"]
    real = [c for c in live if c["state"] != "UNKNOWN"]
    srcs = {s["source_id"]: s for s in d["sources"]}
    fields = {base(c["field_path"]) for c in real}
    missing = [x for x in REQ if x not in fields]
    auth = sum(1 for c in real if srcs[c["source_id"]]["reliability"] == "R1") / len(real) if real else 0
    comp = 1 - len(missing) / len(REQ)
    conf = sum(1 for c in live if c["state"] == "DISPUTED")
    ds = {}
    for c in real: ds.setdefault(base(c["field_path"]), set()).add(c["source_id"])
    ages = [(dt.datetime(2026,12,1) - dt.datetime.strptime(srcs[c["source_id"]]["accessed_at"], "%Y-%m-%dT%H:%M:%SZ")).days for c in real]
    oldest = max(ages) if ages else None
    label = "LOW" if conf or not real else "HIGH" if comp >= .85 and auth >= .8 and oldest is not None and oldest <= 30 else "MEDIUM" if comp >= .5 and auth >= .6 else "LOW"
    d["research_confidence"] = {"label": label, "source_authority_r1_share": round(auth, 2), "completeness": round(comp, 2), "oldest_source_age_days": oldest,
        "fields_with_2plus_sources": sum(1 for v in ds.values() if len(v) >= 2), "open_conflicts": conf, "missing_required_fields": missing,
        "note": "Research confidence only. It is not an editorial rating and not a probability."}
    states = {c["state"] for c in live}
    unk_fields = sorted({base(c["field_path"]) for c in live if c["state"] == "UNKNOWN"})
    why = ["awaiting human verification: every claim is PROPOSED or UNKNOWN; only a human can set VERIFIED (research-engine README)"]
    if conf: why.append("DISPUTED claims need resolution (official pages conflict or look inconsistent)")
    if missing: why.append("no claim yet for: " + ", ".join(missing))
    if unk_fields: why.append("vendor does not state or fetch failed (UNKNOWN): " + ", ".join(unk_fields))
    d["editorial_status"] = "RESEARCHING"
    d["record"]["editorial_hold_reason"] = "; ".join(why)
    d["record"]["research_refreshed_at"] = NOW
    d["updated_at"] = NOW
    json.dump(d, open(f, "w"), indent=2, ensure_ascii=False); open(f, "a").write("\n")
    print(slug, "claims", len(live), "proposed", sum(1 for c in live if c["state"] == "PROPOSED"), "unknown", sum(1 for c in live if c["state"] == "UNKNOWN"), "disputed", conf, "missing", missing, label)
