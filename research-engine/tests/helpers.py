import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from aih.db import connect, add_tool
from aih import sources

PRICING_TEXT = "# Pricing\n### Free\n$0/month\n- Limited agent requests\n### Pro\n$20/month\nPrices shown do not include taxes."


def make_tool(c, name="DemoTool", url="https://demotool.dev"):
    return add_tool(c, {"name": name, "official_website_url": url, "developer_name": "Demo Inc", "primary_category": "writing",
                        "product_type": "WEB_APP", "pricing_model": "FREEMIUM", "free_plan_available": "true",
                        "trial_available": "UNKNOWN", "open_source_status": "PROPRIETARY", "api_availability": "UNKNOWN",
                        "availability_status": "GENERALLY_AVAILABLE"})


def make_source(c, tid, url="https://demotool.dev/pricing", typ="OFFICIAL_PRICING", text=PRICING_TEXT):
    return sources.add_source(c, tid, url, typ, "Demo Inc", content_text=text, notes="test fixture")
