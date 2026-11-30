"""Builds research-data/research.db and exports research-data/tools/*.json from the archived page texts.
Every claim below is created PROPOSED with a verbatim quote that the engine re-checks against the archived text.
Nothing is VERIFIED: only a human reviewer can do that (Phase 2 rule CL-1). Run from research-engine/:
    python research-data/seed_phase3.py
Retrieval: pages were fetched on 2026-11-30 (about 20:52 UTC) with the platform web_fetch tool, not with aih.urlsafe."""
import sys, json, pathlib, os
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from aih.db import *
from aih import sources, claims, drafts
from aih.cli import export_tool

ARCH = ROOT / "research-data" / "archive"
AT = "2026-11-30T20:52:00Z"
NOTE = "Fetched 2026-11-30 with the platform web_fetch tool (Markdown text, HTTP status not reported)."
P, D, L, W = "OFFICIAL_PRICING", "OFFICIAL_DOCS", "OFFICIAL_LEGAL", "OFFICIAL_WEBSITE"

def plan(name, ptype, amount=None, cur=None, per=None, note=""):
    return {"plan_name": name, "plan_type": ptype, "price_amount": amount, "price_currency": cur, "billing_period": per, "note": note}

TOOLS = [
 dict(rec=dict(name="ChatGPT", official_website_url="https://chatgpt.com/", developer_name="OpenAI", primary_category="writing", product_type="WEB_APP",
      official_domains=["openai.com"], pricing_model="FREEMIUM", free_plan_available="true", trial_available="UNKNOWN", open_source_status="PROPRIETARY",
      api_availability="PUBLIC_API", availability_status="GENERALLY_AVAILABLE", supported_platforms=["WEB", "IOS", "ANDROID"], target_audiences=["GENERAL"],
      use_case_summary="General-purpose AI assistant used for drafting and editing text."),
  src=[("pricing", "https://chatgpt.com/pricing", P, "OpenAI", "gpt_p.txt"), ("api", "https://platform.openai.com/docs/overview", D, "OpenAI", "gpt_api.txt")],
  claims=[
   ("pricing", "pricing_details.plans", "The pricing page lists plans named Go, Plus and Pro, plus a Free plan in its feature table.", {"plans": ["Free", "Go", "Plus", "Pro"]}, ["Best for advanced work and productivity", "Plan: Free, Feature: Regular quality & speed updates as models improve, Yes"]),
   ("pricing", "free_plan_available", "The feature table has a Free plan column with entries marked Yes.", "true", ["Plan: Free, Feature: Regular quality & speed updates as models improve, Yes"]),
   ("pricing", "pricing_details.amounts", "Price amounts are absent from the retrieved pricing page text; they were not stated in what was captured.", {"value": "UNKNOWN"}, None),
   ("pricing", "privacy_notes", "The page has a 'Content is used to train our models' row but the per-plan values were not captured; no privacy position can be stated.", {"trains_on_user_data": "UNKNOWN"}, None),
   ("api", "api_availability", "An OpenAI API Platform sign-up landing page exists; endpoints, auth and pricing were not shown in the retrieved text.", "PUBLIC_API", ["Build on the OpenAI API Platform"]),
  ]),
 dict(rec=dict(name="Claude", official_website_url="https://claude.com/", developer_name="Anthropic", primary_category="writing", product_type="WEB_APP",
      official_domains=["anthropic.com", "claude.ai"], pricing_model="FREEMIUM", free_plan_available="true", trial_available="UNKNOWN", open_source_status="PROPRIETARY",
      api_availability="PUBLIC_API", availability_status="GENERALLY_AVAILABLE", supported_platforms=["WEB", "IOS", "ANDROID", "MACOS", "WINDOWS"], target_audiences=["GENERAL", "DEVELOPER"],
      use_case_summary="AI assistant used for writing, analysis and coding help."),
  src=[("pricing", "https://claude.com/pricing", P, "Anthropic", "claude_p.txt"), ("api", "https://docs.claude.com/en/api/overview", D, "Anthropic", "claude_api.txt"),
       ("privacy", "https://www.anthropic.com/legal/privacy", L, "Anthropic", "cl_priv.txt")],
  claims=[
   ("pricing", "pricing_details.free", "A Free plan at $0 with limited usage every 5 hours and every week is listed.", {"plan": "Free", "price": "0", "currency": "USD"}, ["Try Claude $0 Free for everyone", "Limited usage every 5 hours and every week*"]),
   ("pricing", "free_plan_available", "The pricing page lists a Free plan: 'Free for everyone'.", "true", ["Free for everyone"]),
   ("pricing", "pricing_details.pro", "The Pro plan is listed at $17 per month with an annual subscription discount ($200 billed up front), $20 if billed monthly.", {"plan": "Pro", "annual_per_month": "17", "monthly": "20", "currency": "USD"}, ["For everyday work $17 Per month with annual subscription discount ($200 billed up front). $20 if billed monthly."]),
   ("pricing", "pricing_details.max", "The Max plan is listed at $100 and the Ultra plan at $200 (billing period text not captured for these two).", {"max": "100", "ultra": "200", "currency": "USD"}, ["5x Pro usage every 5 hours and every week*", "$200 a month in API credits, up from $100 on Max"]),
   ("api", "api_availability", "Docs describe the Claude API as a RESTful API at api.anthropic.com for sending messages to Claude models.", "PUBLIC_API", ["The Claude API is a RESTful API at `https://api.anthropic.com`"]),
   ("privacy", "privacy_notes", "The privacy policy lists 'training our models' among purposes for using personal data; whether this covers user conversations by plan is not settled by this excerpt.", {"trains_on_user_data": "NEEDS_HUMAN_READING"}, ["To improve the Services and conduct research, including training our models"]),
  ]),
 dict(rec=dict(name="ComfyUI", official_website_url="https://www.comfy.org/", developer_name="Comfy Org", primary_category="image-generation", product_type="DESKTOP_APP",
      official_domains=["comfy.org"], official_repo_prefixes=["github.com/comfyanonymous/", "raw.githubusercontent.com/comfyanonymous/"], pricing_model="OPEN_SOURCE_FREE", free_plan_available="true",
      trial_available="UNKNOWN", open_source_status="OPEN_SOURCE", licence_spdx="GPL-3.0", repository_url="https://github.com/comfyanonymous/ComfyUI",
      api_availability="UNKNOWN", availability_status="GENERALLY_AVAILABLE", supported_platforms=["WINDOWS", "MACOS", "LINUX", "SELF_HOSTED"], target_audiences=["CREATOR", "DEVELOPER"],
      use_case_summary="Node-graph interface for running image, video and audio generation models locally."),
  src=[("repo", "https://github.com/comfyanonymous/ComfyUI", D, "Comfy Org", "comfy_r.txt"), ("lic", "https://raw.githubusercontent.com/comfyanonymous/ComfyUI/master/LICENSE", L, "Comfy Org", "comfy_lic.txt")],
  claims=[
   ("lic", "licence_spdx", "The repository licence file is the GNU General Public License version 3 (SPDX GPL-3.0; the exact -only/-or-later variant was not checked).", "GPL-3.0", ["GNU GENERAL PUBLIC LICENSE Version 3, 29 June 2007"]),
   ("lic", "open_source_status", "The licence file is GPL version 3, a copyleft open-source licence.", "OPEN_SOURCE", ["GNU GENERAL PUBLIC LICENSE Version 3, 29 June 2007"]),
   ("repo", "key_features", "README: runs large open-source models on as low as 4GB VRAM and 8GB RAM (vendor claim, untested).", {"feature": "low-VRAM inference (vendor claim)"}, ["as low as 4GB vram + 8GB ram"]),
   ("repo", "key_features", "README: partner nodes provide access to closed-source models (may carry third-party costs; not researched).", {"feature": "partner nodes"}, ["Partner nodes provide access to the best closed source models"]),
  ]),
 dict(rec=dict(name="Leonardo.Ai", official_website_url="https://leonardo.ai/", developer_name="Leonardo.Ai", primary_category="image-generation", product_type="WEB_APP",
      official_domains=[], pricing_model="FREEMIUM", free_plan_available="true", trial_available="UNKNOWN", open_source_status="PROPRIETARY", api_availability="PAID_API_ONLY",
      availability_status="GENERALLY_AVAILABLE", supported_platforms=["WEB"], target_audiences=["CREATOR", "FREELANCER"], use_case_summary="Web app for generating images and video from prompts."),
  src=[("pricing", "https://leonardo.ai/pricing", P, "Leonardo.Ai", "leo_p.txt"), ("api", "https://docs.leonardo.ai/", D, "Leonardo.Ai", "leo_api.txt")],
  claims=[
   ("pricing", "pricing_details.free", "A FREE plan at $0 per month with 150 fast tokens per day is listed (prices shown excluding tax).", {"plan": "Free", "price": "0", "currency": "USD", "fast_tokens_per_day": 150}, ["$0 /month", "Fast Tokens150 / day"]),
   ("pricing", "free_plan_available", "The pricing page lists a FREE plan.", "true", ["Perfect for casual creators who want to explore AI art"]),
   ("pricing", "pricing_details.paid", "Essential $12, Premium $30 and Ultimate $60 per month are listed, ex. tax.", {"essential": "12", "premium": "30", "ultimate": "60", "currency": "USD", "period": "MONTH"}, ["$12 /month", "$30 /month", "$60 /month"]),
   ("pricing", "free_plan_limitations", "FREE plan: creations are public, model access is Auto only, 1 personal collection.", {"creations": "Public", "models": "Auto Only"}, ["Model AccessAuto Only", "Creations accessPublic"]),
   ("api", "api_availability", "Docs say API access is separate from free or web app subscriptions and needs purchased API credits.", "PAID_API_ONLY", ["API access is separate from free or web app subscriptions."]),
  ]),
 dict(rec=dict(name="Runway", official_website_url="https://runwayml.com/", developer_name="Runway", primary_category="video-generation", product_type="WEB_APP",
      official_domains=[], pricing_model="FREEMIUM", free_plan_available="true", trial_available="UNKNOWN", open_source_status="PROPRIETARY", api_availability="PUBLIC_API",
      availability_status="GENERALLY_AVAILABLE", supported_platforms=["WEB"], target_audiences=["CREATOR"], use_case_summary="Web app for generating and editing video and images with AI models."),
  src=[("pricing", "https://runwayml.com/pricing", P, "Runway", "runway_p.txt"), ("api", "https://docs.dev.runwayml.com/", D, "Runway", "runway_api.txt")],
  claims=[
   ("pricing", "free_plan_available", "A Free plan is listed: 'Free forever', with 125 credits (one time).", "true", ["Free forever. For people looking to explore Runway's AI Tools", "Includes 125 credits (one time)"]),
   ("pricing", "pricing_details.paid", "Standard is shown at $12 ($8.40/month on the yearly toggle), Pro at $28 ($19.60), Max at $76 ($53.20); Standard includes 625 credits/month.", {"standard": ["12", "8.40"], "pro": ["28", "19.60"], "max": ["76", "53.20"], "currency": "USD"}, ["$12 $8.40 /month", "$28 $19.60 /month", "$76 $53.20 /month", "625 credits/mo"]),
   ("pricing", "free_plan_limitations", "Free plan credits are a one-time 125 credits with 5GB asset storage.", {"credits": 125, "recurring": False, "storage_gb": 5}, ["Includes 125 credits (one time)", "5GB asset storage"]),
   ("api", "api_availability", "Runway Dev lets developers use video, image and audio models through one API.", "PUBLIC_API", ["through one API"]),
  ]),
 dict(rec=dict(name="ElevenLabs", official_website_url="https://elevenlabs.io/", developer_name="ElevenLabs", primary_category="audio-voice", product_type="WEB_APP",
      official_domains=[], pricing_model="FREEMIUM", free_plan_available="true", trial_available="UNKNOWN", open_source_status="PROPRIETARY", api_availability="PUBLIC_API",
      availability_status="GENERALLY_AVAILABLE", supported_platforms=["WEB", "API"], target_audiences=["CREATOR", "DEVELOPER"], use_case_summary="Text to speech, speech to text and voice tools."),
  src=[("pricing", "https://elevenlabs.io/pricing", P, "ElevenLabs", "el_p.txt"), ("api", "https://elevenlabs.io/docs/api-reference/introduction", D, "ElevenLabs", "el_api.txt"),
       ("terms", "https://elevenlabs.io/terms-of-use", L, "ElevenLabs", "el_terms.txt")],
  claims=[
   ("pricing", "free_plan_available", "A Free plan at $0/mo is listed (Text to Speech, Speech to Text and other tools).", "true", ["### Free $0/mo"]),
   ("pricing", "pricing_details.paid", "Page shows a Black Friday promotion: Starter $1 first month then $6 per month, Creator $22 per month, Pro $99/mo. Promotional pricing, so it can lapse.", {"starter_first": "1", "starter_then": "6", "creator": "22", "pro": "99", "currency": "USD", "promotional": True}, ["$1 first month Then $6 per month", "Then $22 per month", "$99/mo"]),
   ("api", "api_availability", "Docs say the API can be used over HTTP or WebSocket with official Python and Node.js libraries.", "PUBLIC_API", ["You can interact with the API through HTTP or Websocket requests from any language"]),
   ("terms", "commercial_use_notes", "Terms of Use: free-of-charge users may only use the Services for non-commercial purposes.", {"allowed": "false_on_free_plan", "conditions": "free users non-commercial; paid-plan terms not read in full"}, ["you may only use the Services for non-commercial purposes"]),
  ]),
 dict(rec=dict(name="OpenAI Whisper", official_website_url="https://github.com/openai/whisper", developer_name="OpenAI", primary_category="audio-voice", product_type="MODEL_OR_LIBRARY",
      official_domains=["openai.com"], official_repo_prefixes=["github.com/openai/", "raw.githubusercontent.com/openai/"], pricing_model="OPEN_SOURCE_FREE", free_plan_available="true", trial_available="UNKNOWN",
      open_source_status="OPEN_SOURCE", licence_spdx="MIT", repository_url="https://github.com/openai/whisper", api_availability="UNKNOWN", availability_status="GENERALLY_AVAILABLE",
      supported_platforms=["WINDOWS", "MACOS", "LINUX", "SELF_HOSTED"], target_audiences=["DEVELOPER", "CREATOR"], use_case_summary="Open-source speech recognition model and command-line tool."),
  src=[("repo", "https://github.com/openai/whisper", D, "OpenAI", "whisper_r.txt"), ("lic", "https://raw.githubusercontent.com/openai/whisper/main/LICENSE", L, "OpenAI", "whisper_lic.txt")],
  claims=[
   ("lic", "licence_spdx", "The LICENSE file is titled MIT License, copyright 2022 OpenAI.", "MIT", ["MIT License Copyright (c) 2022 OpenAI"]),
   ("repo", "key_features", "README: code and model weights are released under the MIT License (weights are covered too).", {"feature": "weights under MIT (README statement)"}, ["Whisper's code and model weights are released under the MIT License."]),
   ("lic", "open_source_status", "The LICENSE file is the MIT License.", "OPEN_SOURCE", ["Permission is hereby granted, free of charge, to any person obtaining a copy"]),
   ("lic", "commercial_use_notes", "MIT grants rights to use, modify, distribute and sell copies of the software; this covers the software, not legal advice.", {"allowed": "true", "conditions": "keep copyright and licence notice"}, ["to use, copy, modify, merge, publish, distribute, sublicense, and/or sell"]),
  ]),
 dict(rec=dict(name="Cursor", official_website_url="https://cursor.com/", developer_name="UNKNOWN", primary_category="coding-development", product_type="DESKTOP_APP",
      official_domains=[], pricing_model="FREEMIUM", free_plan_available="UNKNOWN", trial_available="UNKNOWN", open_source_status="UNKNOWN", api_availability="UNKNOWN",
      availability_status="UNKNOWN", supported_platforms=[], target_audiences=["DEVELOPER"], use_case_summary="Coding assistant (identity of the current product needs human review)."),
  src=[("pricing", "https://cursor.com/pricing", P, "UNKNOWN", "cursor_p.txt"), ("docs", "https://docs.cursor.com/", D, "UNKNOWN", "cursor_docs.txt")],
  claims=[
   ("pricing", "pricing_details.retrieved", "As retrieved, cursor.com/pricing shows plans Free, Plus $8/month, Premium $30/month, Super $100/month, Ultra $200/month with Grok features.", {"retrieved_plans": ["Free", "Plus 8", "Premium 30", "Super 100", "Ultra 200"]}, ["$8/month", "Grok Chat, Voice, Imagine, and Build"]),
   ("docs", "description", "As retrieved, docs.cursor.com describes the Agents Window as the Grok Build desktop app.", {"retrieved": "Grok Build desktop app"}, ["The Agents Window is the Grok Build desktop app"]),
  ], dispute=["pricing_details.retrieved", "description"],
  dispute_note="Retrieved page content describes Grok/X products on cursor.com, which does not match the product the library intends to list. Possible rebrand, acquisition, page fault or fetch error. A human must open the page. Not usable as evidence until resolved."),
 dict(rec=dict(name="Perplexity", official_website_url="https://www.perplexity.ai/", developer_name="Perplexity AI", primary_category="research-knowledge", product_type="WEB_APP",
      official_domains=[], pricing_model="FREEMIUM", free_plan_available="UNKNOWN", trial_available="UNKNOWN", open_source_status="PROPRIETARY", api_availability="PUBLIC_API",
      availability_status="GENERALLY_AVAILABLE", supported_platforms=["WEB"], target_audiences=["GENERAL", "FREELANCER"], use_case_summary="Answer engine that searches the web and cites sources."),
  src=[("pricing", "https://www.perplexity.ai/pro", P, "Perplexity AI", "pplx_p.txt"), ("api", "https://docs.perplexity.ai/", D, "Perplexity AI", "pplx_api.txt")],
  claims=[
   ("pricing", "pricing_details.top_tier", "A higher tier is listed at US$167 per month billed annually; its plan name was not captured, and the Pro price was not captured.", {"price": "167", "currency": "USD", "period": "MONTH (billed annually)", "plan_name": "NOT_CAPTURED"}, ["US$167 /month when billed annually"]),
   ("pricing", "free_plan_available", "The retrieved page does not state whether a free plan exists.", {"value": "UNKNOWN"}, None),
   ("api", "api_availability", "Docs describe an API platform with several APIs for research and Q&A.", "PUBLIC_API", ["The Perplexity API Platform is seven APIs that"]),
  ]),
 dict(rec=dict(name="n8n", official_website_url="https://n8n.io/", developer_name="n8n GmbH", primary_category="automation-agents", product_type="AGENT_PLATFORM",
      official_domains=[], official_repo_prefixes=["github.com/n8n-io/", "raw.githubusercontent.com/n8n-io/"], pricing_model="OPEN_SOURCE_WITH_PAID_HOSTING", free_plan_available="true", trial_available="UNKNOWN",
      open_source_status="SOURCE_AVAILABLE", licence_spdx=None, repository_url="https://github.com/n8n-io/n8n", api_availability="UNKNOWN", availability_status="GENERALLY_AVAILABLE",
      supported_platforms=["WEB", "SELF_HOSTED"], target_audiences=["DEVELOPER", "SOLOPRENEUR"], use_case_summary="Workflow automation platform with AI nodes, hosted or self-hosted."),
  src=[("pricing", "https://n8n.io/pricing/", P, "n8n GmbH", "n8n_p.txt"), ("lic", "https://raw.githubusercontent.com/n8n-io/n8n/master/LICENSE.md", L, "n8n GmbH", "n8n_lic.txt")],
  claims=[
   ("pricing", "pricing_details.paid", "Hosted plans: Starter 20 EUR/mo and Pro 50 EUR/mo billed annually, Business 667 EUR/mo billed annually, Enterprise contact sales.", {"starter": "20", "pro": "50", "business": "667", "currency": "EUR", "billed": "annually"}, ["20€/mo, billed annually", "50€/mo, billed annually", "667€/mo, billed annually"]),
   ("pricing", "free_plan_available", "A self-hosted Community Edition is available on GitHub; no free hosted plan is listed on the pricing page.", "true", ["A standard, self-hosted version of n8n is available on GitHub."]),
   ("lic", "open_source_status", "LICENSE.md uses the Sustainable Use License for most of the code and a separate Enterprise licence for .ee files. This is source-available, not an OSI open-source licence.", "SOURCE_AVAILABLE", ["the Sustainable Use License"]),
  ]),
 dict(rec=dict(name="Zapier", official_website_url="https://zapier.com/", developer_name="Zapier", primary_category="automation-agents", product_type="WEB_APP",
      official_domains=[], pricing_model="FREEMIUM", free_plan_available="true", trial_available="UNKNOWN", open_source_status="PROPRIETARY", api_availability="PUBLIC_API",
      availability_status="GENERALLY_AVAILABLE", supported_platforms=["WEB"], target_audiences=["SOLOPRENEUR", "FREELANCER"], use_case_summary="No-code workflow automation connecting apps."),
  src=[("pricing", "https://zapier.com/pricing", P, "Zapier", "zap_p.txt"), ("api", "https://docs.zapier.com/", D, "Zapier", "zap_api.txt")],
  claims=[
   ("pricing", "free_plan_available", "The plan comparison table has Free, Professional, Team and Enterprise columns (a Free plan exists; limits and prices were not captured).", "true", ["| Collaboration tools | Free | Professional | Team | Enterprise |"]),
   ("pricing", "pricing_details.amounts", "Price amounts are absent from the retrieved pricing page text (task-tier selector is client-side).", {"value": "UNKNOWN"}, None),
   ("api", "api_availability", "Developer docs cover MCP, SDK, integrations and embedding.", "PUBLIC_API", ["Documentation for Zapier's developer platform."]),
  ]),
 dict(rec=dict(name="Notion", official_website_url="https://www.notion.com/", developer_name="Notion Labs", primary_category="productivity", product_type="WEB_APP",
      official_domains=[], pricing_model="FREEMIUM", free_plan_available="true", trial_available="UNKNOWN", open_source_status="PROPRIETARY", api_availability="PUBLIC_API",
      availability_status="GENERALLY_AVAILABLE", supported_platforms=["WEB", "MACOS", "WINDOWS", "IOS", "ANDROID"], target_audiences=["GENERAL", "SOLOPRENEUR"], use_case_summary="Workspace for notes, docs, databases and AI features."),
  src=[("pricing", "https://www.notion.com/pricing", P, "Notion Labs", "notion_p.txt"), ("api", "https://developers.notion.com/", D, "Notion Labs", "notion_api.txt")],
  claims=[
   ("pricing", "pricing_details.plans", "Free $0, Plus $10, Business $20 per seat per month; Enterprise custom pricing. Plus includes a trial of Notion AI.", {"free": "0", "plus": "10", "business": "20", "currency": "USD", "unit": "per seat per month"}, ["$0 per seat / month", "$10 per seat / month", "$20 per seat / month", "Trial of Notion AI"]),
   ("pricing", "free_plan_available", "A Free plan at $0 per seat per month is listed for individuals.", "true", ["$0 per seat / month For individuals to organize personal projects and life."]),
   ("api", "api_availability", "Developer docs show how to create a page with a personal access token and a single API request.", "PUBLIC_API", ["Create a page in your Notion workspace with a personal access token and a single API request."]),
  ]),
 dict(rec=dict(name="Gamma", official_website_url="https://gamma.app/", developer_name="Gamma", primary_category="business-marketing", product_type="WEB_APP",
      official_domains=[], pricing_model="FREEMIUM", free_plan_available="true", trial_available="UNKNOWN", open_source_status="PROPRIETARY", api_availability="UNKNOWN",
      availability_status="GENERALLY_AVAILABLE", supported_platforms=["WEB"], target_audiences=["FREELANCER", "SOLOPRENEUR"],
      use_case_summary="AI presentation, document and website builder (would sit under 'design' if ADR 0002 is accepted)."),
  src=[("pricing", "https://gamma.app/pricing", P, "Gamma", "gamma_p.txt")],
  claims=[
   ("pricing", "free_plan_available", "A Free plan is listed ('Create up to 10 slides per prompt', no credit card required).", "true", ["Create up to 10 slides per prompt", "No credit card required"]),
   ("pricing", "free_plan_limitations", "Free: up to 10 slides per prompt. Plus: up to 100 slides per prompt and removes Gamma branding.", {"free_slides_per_prompt": 10, "plus_slides_per_prompt": 100}, ["Create up to 10 slides per prompt", "Create up to 100 slides per prompt"]),
   ("pricing", "pricing_details.amounts", "Price amounts are absent from the retrieved pricing page text.", {"value": "UNKNOWN"}, None),
  ]),
]

def build(db_path):
    if os.path.exists(db_path): os.remove(db_path)
    c = connect(str(db_path))
    out = []
    with c:
        for spec in TOOLS:
            rec = dict(spec["rec"]); rec.setdefault("official_domains", [])
            rec["record_status_note"] = "Field values in this record are PROPOSED from the claims below; none is VERIFIED."
            rec["is_illustrative_note"] = "Real product; record is research output, not approved content."
            st, dup, why = __import__("aih.dedupe", fromlist=["x"]).check_candidate(c, rec["name"], rec["official_website_url"])
            c.execute("INSERT INTO candidate(input_name,input_url,normalized_name,normalized_domain,discovery_status,duplicate_of,reason,created_at) VALUES(?,?,?,?,?,?,?,?)",
                      (rec["name"], rec["official_website_url"], "", None, st, dup, why, now()))
            assert st == "NEW", (rec["name"], st, why)
            tid = add_tool(c, rec, "operator:ai-research-run")
            sess = c.execute("INSERT INTO research_session(tool_id,started_at,status,operator,mode,notes) VALUES(?,?,?,?,?,?)", (tid, AT, "CLOSED", "AI_ASSISTANT run for the owner", "AI_ASSISTED", "pages fetched with platform web_fetch; claims proposed by an AI assistant")).lastrowid
            sids = {}
            for key, url, typ, pub, fn in spec["src"]:
                text = (ARCH / fn).read_text()
                sids[key] = sources.add_source(c, tid, url, typ, pub, content_text=text, notes=NOTE, accessed_at=AT, http_status=None, actor="AI_ASSISTANT")
            ids = {}
            for key, fp, stmt, val, quotes in spec["claims"]:
                if quotes is None:
                    cid = claims.record_unknown(c, tid, fp, stmt, sids[key], "AI_ASSISTANT", "not stated in the captured page text")
                else:
                    cid = claims.propose_claim(c, tid, fp, stmt, val, sids[key], quotes, "AI_ASSISTANT")
                ids[fp] = cid
            for fp in spec.get("dispute", []):
                claims.dispute_claim(c, ids[fp], "engine:conflict-flag", spec["dispute_note"])
            c.execute("UPDATE research_session SET ended_at=? WHERE session_id=?", (AT, sess))
            claims.refresh_tool_status(c, tid)
            out.append(tid)
    return c, out

if __name__ == "__main__":
    dbp = ROOT / "research-data" / "research.db"
    c, ids = build(dbp)
    (ROOT / "research-data" / "tools").mkdir(exist_ok=True)
    for tid in ids:
        rec = export_tool(c, tid)
        (ROOT / "research-data" / "tools" / f"{rec['slug']}.json").write_text(json.dumps(rec, indent=2, default=str, ensure_ascii=False) + "\n")
    print("seeded", len(ids), "tools")
