"""Local search over eligible tools only (no external search API). Parameterless in-memory scoring over data the
content service already loaded through parameterised SQL, so user text never reaches SQL."""
import json, re, unicodedata
from . import taxonomy
from .content import paginate, PRICING_LABEL

MAX_QUERY_CHARS = 80
MAX_TOKENS = 8
MAX_RESULTS = 50
STOP = {"ai", "tool", "tools", "for", "the", "a", "an", "and", "of", "to", "with", "best", "top", "in", "on", "my", "i", "need", "that", "app", "apps"}
# Search words mapped to Phase 2 category slugs and pricing classes (vocabulary only, not taxonomy definitions).
CATEGORY_WORDS = {
    "writing": "writing", "writer": "writing", "copy": "writing", "text": "writing", "email": "writing",
    "image": "image-generation", "images": "image-generation", "picture": "image-generation", "art": "image-generation",
    "video": "video-generation", "videos": "video-generation", "audio": "audio-voice", "voice": "audio-voice", "speech": "audio-voice", "music": "audio-voice",
    "coding": "coding-development", "code": "coding-development", "developer": "coding-development", "programming": "coding-development",
    "research": "research-knowledge", "knowledge": "research-knowledge", "automation": "automation-agents", "automate": "automation-agents", "agents": "automation-agents",
    "productivity": "productivity", "notes": "productivity", "meetings": "productivity", "marketing": "business-marketing", "business": "business-marketing", "seo": "business-marketing",
    "design": "design", "presentation": "design", "presentations": "design", "slides": "design", "education": "education", "learning": "education", "study": "education"}
PRICING_WORDS = {"free": {"FREE", "FREEMIUM", "OPEN_SOURCE_FREE"}, "freemium": {"FREEMIUM"}, "opensource": {"OPEN_SOURCE_FREE", "OPEN_SOURCE_WITH_PAID_HOSTING"},
                 "open-source": {"OPEN_SOURCE_FREE", "OPEN_SOURCE_WITH_PAID_HOSTING"}, "paid": {"PAID_SUBSCRIPTION", "PAID_ONE_TIME", "USAGE_BASED"}}


def normalize(raw):
    """NFKC, strip control chars, lowercase, collapse spaces, cap length. Returns '' for unusable input."""
    if not isinstance(raw, str):
        return ""
    s = unicodedata.normalize("NFKC", raw)
    s = "".join(ch if (ch.isprintable() or ch.isspace()) else " " for ch in s)
    s = re.sub(r"\s+", " ", s).strip().lower()
    return s[:MAX_QUERY_CHARS]


def tokens(q):
    toks = [t for t in re.findall(r"[a-z0-9][a-z0-9\-\.\+]*", q) if t]
    return toks[:MAX_TOKENS]


def _stem(t):
    for suf in ("ators", "ator", "ing", "ers", "er", "s"):
        if t.endswith(suf) and len(t) - len(suf) >= 4:
            return t[:-len(suf)]
    return t


class SearchService:
    def __init__(self, content, page_size=5):
        self.content = content
        self.page_size = page_size

    def parse(self, raw):
        q = normalize(raw)
        toks = tokens(q)
        words = [t for t in toks if t not in STOP]
        return q, toks, words

    async def search(self, raw, page=1):
        q, toks, words = self.parse(raw)
        if len(q) < 2 or not toks:
            return None                                   # caller shows 'query too short'
        cats = {CATEGORY_WORDS[w] for w in words if w in CATEGORY_WORDS}
        pricing = set()
        for w in words:
            pricing |= PRICING_WORDS.get(w, set())
        if "open source" in q or "open-source" in q or "opensource" in q:
            pricing |= PRICING_WORDS["opensource"]
            words = [w for w in words if w not in ("open", "source", "opensource", "open-source")] or words
        free_only = "free" in words
        scored = []
        for t in await self.content._load_tools():
            row, rec, by, card = t
            name = card.name.lower()
            aliases = [a.lower() for a in (rec.get("aliases") or [])] if isinstance(rec.get("aliases"), list) else []
            try:
                aliases += [a.lower() for a in json.loads(row["aliases_json"] or "[]")]
            except (ValueError, TypeError):
                pass
            blob_feat = " ".join(by.get("key_features", [])).lower()
            blob_desc = card.summary.lower() + " " + (by["description"][0].lower())
            tagtext = " ".join(card.tags).replace("-", " ")
            score = 0
            if q == name: score += 100
            elif name.startswith(q): score += 70
            elif q in name: score += 50
            if any(q == a for a in aliases): score += 80
            for w in words:
                s = _stem(w)
                if w in name or s in name: score += 30
                if any(w in a for a in aliases): score += 25
                if s in tagtext: score += 18
                if s in blob_desc: score += 10
                if s in blob_feat: score += 6
                if s in card.category.replace("-", " ") or s in taxonomy.label(card.category).lower(): score += 8
            if card.category in cats: score += 20
            if pricing and card.pricing_model in pricing: score += 12
            if free_only and card.pricing_model not in PRICING_WORDS["free"]: score = 0   # "free X" must not return paid tools
            if cats and card.category not in cats and score < 30: score = 0
            if score > 0:
                scored.append((-score, name, card))
        scored.sort(key=lambda x: (x[0], x[1]))
        cards = [c for _, _, c in scored][:MAX_RESULTS]
        return paginate(cards, page, self.page_size)
