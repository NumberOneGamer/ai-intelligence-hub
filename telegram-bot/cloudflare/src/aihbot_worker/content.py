"""Content query service. Reads the Phase 3 research tables (authoritative) and the additive Phase 4 content tables.
Enforces publication and access rules centrally. The bot never keeps its own copy of tool facts.

PUBLIC ELIGIBILITY RULE (temporary assumption TA-1, see docs/04-telegram-bot-core/04): a tool is shown only if
  editorial_status in (APPROVED, PUBLISHED) AND is_illustrative = 0 AND verification_status in (VERIFIED, PARTIALLY_VERIFIED)
  AND it has a VERIFIED, unexpired 'description' claim AND a VERIFIED, unexpired pricing claim (pricing_details* or free_plan_available).
Every fact shown comes from a VERIFIED, unexpired claim. PROPOSED, UNKNOWN, DISPUTED, EXPIRED and SUPERSEDED claims are never shown."""
import json, math, time
from dataclasses import dataclass, field
from . import taxonomy
from .access import AccessLevel, AccessPolicy

ELIGIBLE_EDITORIAL = ("APPROVED", "PUBLISHED")
ELIGIBLE_VERIFICATION = ("VERIFIED", "PARTIALLY_VERIFIED")
PRICING_LABEL = {"FREE": "Completely free", "FREEMIUM": "Free plan plus paid plans", "FREE_TRIAL_THEN_PAID": "Free trial, then paid",
                 "PAID_SUBSCRIPTION": "Paid subscription", "PAID_ONE_TIME": "One-time payment", "USAGE_BASED": "Pay per use",
                 "OPEN_SOURCE_FREE": "Open source, free", "OPEN_SOURCE_WITH_PAID_HOSTING": "Open source, paid hosting available",
                 "CONTACT_SALES": "Contact sales"}
PRICING_FILTERS = {"all": None, "free": {"FREE"}, "freemium": {"FREEMIUM"}, "trial": {"FREE_TRIAL_THEN_PAID"},
                   "oss": {"OPEN_SOURCE_FREE", "OPEN_SOURCE_WITH_PAID_HOSTING"}}
RESOURCE_LABEL = {"COMPLETELY_FREE": "Completely free", "FREE_TIER": "Free tier (limits apply)", "FREE_TRIAL": "Free trial (time limited)",
                  "OPEN_SOURCE": "Open source", "FREEMIUM": "Freemium", "LEARNING": "Free learning resource",
                  "TEMPLATE": "Free template", "TUTORIAL": "Free tutorial"}
PREVIEW_LABEL = {"SAMPLE_WORKFLOW": "Sample workflow", "EXAMPLE_COMPARISON": "Example comparison",
                 "FEATURE_EXPLAINER": "Premium feature", "MEMBER_BENEFIT": "Member benefit"}


def _now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


@dataclass
class Page:
    items: list
    page: int
    pages: int
    total: int


def paginate(items, page, size):
    total = len(items)
    pages = max(1, math.ceil(total / size))
    page = min(max(1, int(page)), pages)
    return Page(items[(page - 1) * size: page * size], page, pages, total)


@dataclass
class ToolCard:
    slug: str; name: str; category: str; summary: str; pricing_model: str; last_verified: str
    tags: list = field(default_factory=list); featured: bool = False


@dataclass
class ToolDetail:
    card: ToolCard; developer: str; website: str; description: str; features: list; limitations: list
    pricing: list; free_plan: str; open_source: str; integrations: list; use_cases: list; subcategory: str
    rating: object; workflows: list


@dataclass
class WorkflowCard:
    slug: str; title: str; summary: str; difficulty: str; access: str; category: str


@dataclass
class WorkflowView:
    card: WorkflowCard; full: bool; problem: str; audiences: list; outcome: str; tools: list; accounts: list; time: str; cost: str
    limitations: list; alternatives: list; verification: str; executed_note: str; steps: list; step_count: int


@dataclass
class ResourceCard:
    title: str; kind: str; summary: str; url: str; source_note: str; verification: str; verified_at: str


@dataclass
class PreviewCard:
    preview_id: str; title: str; kind: str; teaser: str


def _loads(s, default):
    try:
        v = json.loads(s)
        return v if isinstance(v, type(default)) else default
    except (TypeError, ValueError):
        return default


class ContentService:
    """Async port. One request builds one instance, so tool rows are loaded at most once per request (_tools cache)."""

    def __init__(self, db, access=None, page_size=5):
        self.db = db
        self.access = access or AccessPolicy(db)
        self.page_size = page_size
        self._tools = None

    # ---------- tools ----------
    async def _load_tools(self):
        if self._tools is not None:
            return self._tools
        now = _now_iso()
        rows = await self.db.all(
            f"SELECT * FROM tool WHERE is_illustrative=0 AND editorial_status IN ({','.join('?' * len(ELIGIBLE_EDITORIAL))}) "
            f"AND verification_status IN ({','.join('?' * len(ELIGIBLE_VERIFICATION))}) ORDER BY name",
            ELIGIBLE_EDITORIAL + ELIGIBLE_VERIFICATION)
        if not rows:                       # empty library (today's real state): one query, no claim scan
            self._tools = []
            return self._tools
        facts = {}
        for r in await self.db.all("SELECT tool_id, field_path, statement, verified_at FROM claim WHERE state='VERIFIED' "
                                     "AND (expires_at IS NULL OR expires_at > ?) ORDER BY claim_id", (now,)):
            facts.setdefault(r["tool_id"], []).append((r["field_path"].split(".")[0].split("#")[0], r["statement"], r["verified_at"] or ""))
        out = []
        for r in rows:
            f = facts.get(r["tool_id"], [])
            by = {}
            for base, st, va in f:
                by.setdefault(base, []).append(st)
            desc = by.get("description", [None])[0]
            priced = by.get("pricing_details") or by.get("free_plan_available")
            if not desc or not priced:
                continue
            rec = _loads(r["record_json"], {})
            model = rec.get("pricing_model", "")
            if model not in PRICING_LABEL:
                continue
            tags = [t[4:] for t in rec.get("tags", []) if isinstance(t, str) and t.startswith("use:")][:8] if isinstance(rec.get("tags"), list) else []
            card = ToolCard(r["slug"], r["name"], r["primary_category"], desc[:200], model, max(v for _, _, v in f), tags, rec.get("featured") is True)
            out.append((r, rec, by, card))
        self._tools = out
        return out

    async def eligible_cards(self):
        return [t[3] for t in await self._load_tools()]

    async def count_tools(self):
        return len(await self._load_tools())

    async def list_tools(self, kind="all", page=1, category=None, pricing="all", tag=None, preferred_categories=(), preferred_pricing="any"):
        cards = await self.eligible_cards()
        if category is not None:
            cards = [c for c in cards if c.category == category]
        pf = PRICING_FILTERS.get(pricing)
        if pf is not None:
            cards = [c for c in cards if c.pricing_model in pf]
        if tag:
            cards = [c for c in cards if tag in c.tags]
        if kind == "featured":
            cards = [c for c in cards if c.featured]
        elif kind == "recent":
            cards = sorted(cards, key=lambda c: c.last_verified, reverse=True)
        elif kind in ("free", "freemium", "oss"):
            cards = [c for c in cards if c.pricing_model in PRICING_FILTERS[kind]]
        elif kind == "recommended":
            cats = set(preferred_categories)
            ppf = PRICING_FILTERS.get(preferred_pricing)
            cards = [c for c in cards if (not cats or c.category in cats) and (ppf is None or c.pricing_model in ppf)] if (cats or ppf) else []
        return paginate(cards, page, self.page_size)

    async def category_counts(self):
        counts = {s: 0 for s, _ in taxonomy.categories()}
        for c in await self.eligible_cards():
            if c.category in counts:
                counts[c.category] += 1
        return counts

    async def popular_categories(self):
        return sorted([(s, n) for s, n in (await self.category_counts()).items() if n > 0], key=lambda x: (-x[1], x[0]))

    async def use_case_tags(self):
        seen = {}
        for c in await self.eligible_cards():
            for t in c.tags:
                seen[t] = seen.get(t, 0) + 1
        return sorted(seen.items(), key=lambda x: (-x[1], x[0]))

    async def tool_detail(self, slug):
        for r, rec, by, card in await self._load_tools():
            if card.slug != slug:
                continue
            rating = None
            er = rec.get("editorial_rating")
            if isinstance(er, dict) and isinstance(er.get("score"), (int, float)) and 1 <= er["score"] <= 5 and er.get("rated_at"):
                rating = {"score": er["score"], "rated_at": er["rated_at"]}
            sub = rec.get("subcategory") if rec.get("subcategory") in taxonomy.subcategories(r["primary_category"]) else ""
            return ToolDetail(card, r["developer_name"] or "", r["official_website_url"], by["description"][0], by.get("key_features", [])[:8],
                              by.get("free_plan_limitations", [])[:5], (by.get("pricing_details") or [])[:5],
                              (by.get("free_plan_available") or [""])[0], (by.get("open_source_status") or [""])[0],
                              by.get("integrations", [])[:6], [t.replace("-", " ") for t in card.tags][:5], sub, rating,
                              await self._workflow_cards_for_tool(r["tool_id"]))
        return None

    # ---------- workflows ----------
    async def _eligible_workflow_rows(self):
        eligible_tool_ids = {t[0]["tool_id"] for t in await self._load_tools()}
        rows = await self.db.all(
            f"SELECT * FROM workflow WHERE is_illustrative=0 AND editorial_status IN ({','.join('?' * len(ELIGIBLE_EDITORIAL))}) "
            f"AND verification_status IN ({','.join('?' * len(ELIGIBLE_VERIFICATION))}) ORDER BY title",
            ELIGIBLE_EDITORIAL + ELIGIBLE_VERIFICATION)
        out = []
        for r in rows:
            req = [x["tool_id"] for x in await self.db.all("SELECT tool_id FROM workflow_tool WHERE workflow_id=? AND role='REQUIRED'", (r["workflow_id"],))]
            if not req or any(t not in eligible_tool_ids for t in req):
                continue          # every required tool must itself be publishable
            out.append(r)
        return out

    @staticmethod
    def _wcard(r):
        return WorkflowCard(r["slug"], r["title"], r["summary"], r["difficulty"], r["access_level"], r["primary_category"])

    async def _workflow_cards_for_tool(self, tool_id):
        ids = {r["workflow_id"] for r in await self.db.all("SELECT workflow_id FROM workflow_tool WHERE tool_id=?", (tool_id,))}
        return [self._wcard(r) for r in await self._eligible_workflow_rows() if r["workflow_id"] in ids][:3]

    async def list_workflows(self, page=1, category=None):
        cards = [self._wcard(r) for r in await self._eligible_workflow_rows() if category is None or r["primary_category"] == category]
        return paginate(cards, page, self.page_size)

    async def get_workflow(self, slug, user_id):
        """Server-side enforcement: steps and instructions of a PREMIUM workflow are only loaded for entitled users."""
        for r in await self._eligible_workflow_rows():
            if r["slug"] != slug:
                continue
            card = self._wcard(r)
            full = await self.access.can_read_full(user_id, AccessLevel.parse(r["access_level"]))
            names = {x["tool_id"]: x["name"] for x in await self.db.all("SELECT tool_id,name FROM tool")}
            tools = [(names[x["tool_id"]], x["role"]) for x in await self.db.all("SELECT tool_id,role FROM workflow_tool WHERE workflow_id=? ORDER BY role, tool_id", (r["workflow_id"],)) if x["tool_id"] in names]
            steps = []
            n_steps = await self.db.value("SELECT count(*) FROM workflow_step WHERE workflow_id=?", (r["workflow_id"],))
            if full:
                steps = [(s["position"], s["title"], s["instruction"], s["expected_result"]) for s in
                         await self.db.all("SELECT * FROM workflow_step WHERE workflow_id=? ORDER BY position", (r["workflow_id"],))]
            t = ""
            if r["estimated_minutes_min"] and r["estimated_minutes_max"]:
                basis = "from an editor test run" if r["time_basis"] == "EDITOR_TEST_RUN" else "estimate, not measured"
                t = f"{r['estimated_minutes_min']} to {r['estimated_minutes_max']} minutes ({basis})"
            cost = {"FREE_POSSIBLE": "Can be done with free plans", "PAID_REQUIRED": "Needs at least one paid plan", "UNKNOWN": "Cost not confirmed"}[r["cost_status"]]
            if r["cost_notes"]:
                cost += f". {r['cost_notes']}"
            executed = (f"Tested by AIH editors on {r['tested_at'][:10]}." if r["tested_at"]
                        else "Documented but NOT executed by AIH. The steps have not been tested.")
            return WorkflowView(card, full, r["problem_solved"], _loads(r["audiences_json"], []), r["expected_outcome"], tools,
                                _loads(r["required_accounts_json"], []), t, cost, _loads(r["limitations_json"], []),
                                _loads(r["alternatives_json"], []), r["verification_status"], executed, steps, n_steps or 0)
        return None

    # ---------- resources and previews ----------
    async def list_resources(self, kind=None, page=1):
        q = (f"SELECT * FROM resource WHERE is_illustrative=0 AND access_level='PUBLIC' AND editorial_status IN ({','.join('?' * len(ELIGIBLE_EDITORIAL))}) "
             f"AND verification_status IN ({','.join('?' * len(ELIGIBLE_VERIFICATION))}) AND source_note<>''")
        args = list(ELIGIBLE_EDITORIAL + ELIGIBLE_VERIFICATION)
        if kind in RESOURCE_LABEL:
            q += " AND kind=?"; args.append(kind)
        rows = await self.db.all(q + " ORDER BY title", args)
        cards = [ResourceCard(r["title"], r["kind"], r["summary"], r["url"], r["source_note"], r["verification_status"], r["verified_at"] or "") for r in rows]
        return paginate(cards, page, self.page_size)

    async def _all_previews(self):
        rows = await self.db.all(f"SELECT * FROM premium_preview WHERE is_illustrative=0 AND editorial_status IN ({','.join('?' * len(ELIGIBLE_EDITORIAL))}) ORDER BY title",
                                   ELIGIBLE_EDITORIAL)
        return [PreviewCard(r["preview_id"], r["title"], r["kind"], r["teaser"]) for r in rows]

    async def list_previews(self, page=1):
        return paginate(await self._all_previews(), page, self.page_size)

    async def get_preview(self, preview_id):
        for p in await self._all_previews():
            if p.preview_id == preview_id:
                return p
        return None

    async def premium_workflow_cards(self):
        return [self._wcard(r) for r in await self._eligible_workflow_rows() if r["access_level"] == "PREMIUM"]
