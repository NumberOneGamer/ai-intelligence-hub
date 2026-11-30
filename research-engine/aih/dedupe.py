import re, json, unicodedata
from .urlsafe import normalize_url, registrable_domain, UnsafeURL
import urllib.parse

SUFFIXES = (" ai", " inc", " ltd", " llc", " labs", " app", ".ai", ".com", ".io")


def normalize_name(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 .]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    for suf in SUFFIXES:
        if s.endswith(suf) and len(s) > len(suf) + 2:
            s = s[: -len(suf)].strip()
    return s.replace(" ", "").replace(".", "")


def domain_of(url):
    try:
        return registrable_domain(urllib.parse.urlsplit(normalize_url(url)).hostname)
    except UnsafeURL:
        return None


def check_candidate(c, name, url=None, aliases=()):
    """Return (status, duplicate_of_tool_id or None, reason). Never auto-merges: an ambiguous match is
    NEEDS_HUMAN_REVIEW, a domain match plus name match is DUPLICATE_SUSPECTED (still a human decision)."""
    nn = normalize_name(name)
    dom = domain_of(url) if url else None
    if url and dom is None:
        return "REJECTED_UNSUPPORTED", None, "URL is not a valid public https URL"
    if not nn:
        return "REJECTED_UNSUPPORTED", None, "empty name"
    hits = []
    for r in c.execute("SELECT tool_id,name,official_website_url,aliases_json,record_json FROM tool"):
        names = {normalize_name(r["name"])} | {normalize_name(a) for a in json.loads(r["aliases_json"])}
        doms = {domain_of(r["official_website_url"])} | {domain_of("https://" + d) for d in json.loads(r["record_json"]).get("official_domains", [])}
        by_name = nn in names or any(normalize_name(a) in names for a in aliases)
        by_dom = dom is not None and dom in doms
        if by_name or by_dom:
            hits.append((r["tool_id"], by_name, by_dom))
    if not hits:
        return "NEW", None, "no match on normalized name, aliases or domain"
    if len(hits) > 1:
        return "NEEDS_HUMAN_REVIEW", hits[0][0], "matches several existing tools: " + ", ".join(h[0] for h in hits)
    tid, by_name, by_dom = hits[0]
    if by_name and by_dom:
        return "DUPLICATE_SUSPECTED", tid, "same normalized name and same registrable domain"
    return "NEEDS_HUMAN_REVIEW", tid, ("same domain, different name (rebrand or sibling product?)" if by_dom else "same name, different domain (name collision?)")
