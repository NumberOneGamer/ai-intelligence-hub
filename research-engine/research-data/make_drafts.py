"""Generates one unpublished draft per Phase 2 template (1-9) from research.db and writes them to research-data/drafts/."""
import sys, pathlib, sqlite3
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from aih.db import connect
from aih import drafts
db = ROOT / "research-data" / "research.db"
c = connect(str(db)); c.row_factory = sqlite3.Row
tid = lambda slug: c.execute("SELECT tool_id FROM tool WHERE slug=?", (slug,)).fetchone()[0]
plan = [("TOOL_DISCOVERY", ["claude"]), ("FULL_TOOL_REVIEW", ["notion"]), ("TOOL_COMPARISON", ["n8n", "zapier"]),
        ("WORKFLOW_TUTORIAL", ["openai-whisper", "claude", "elevenlabs"]), ("WEEKLY_DIGEST", ["chatgpt", "claude", "comfyui", "leonardo-ai", "runway", "elevenlabs", "openai-whisper", "perplexity", "n8n", "zapier", "notion", "gamma"]),
        ("PRODUCT_UPDATE", ["runway"]), ("FREE_RESOURCE", ["openai-whisper"]), ("PRICING_CHANGE_ALERT", ["elevenlabs"]), ("PREMIUM_RECOMMENDATION", ["leonardo-ai"])]
out = ROOT / "research-data" / "drafts"; out.mkdir(exist_ok=True)
with c:
    for tpl, slugs in plan:
        did, text, missing = drafts.build(c, tpl, [tid(s) for s in slugs])
        assert drafts.validate_draft(tpl, text) == [], tpl
        (out / f"{tpl.lower()}__{slugs[0]}.md").write_text(text + "\n")
        print(tpl, did, "missing:", len(missing))
