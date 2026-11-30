import hashlib, json, urllib.parse
from .db import *
SHARED_HOSTS = {'github.com', 'githubusercontent.com', 'gitlab.com', 'huggingface.co',
                # Phase 8 finding P8-F07: anyone can register a subdomain here, so the domain alone proves nothing
                'github.io', 'vercel.app', 'netlify.app', 'pages.dev', 'herokuapp.com', 'web.app', 'firebaseapp.com',
                'onrender.com', 'fly.dev', 'azurewebsites.net', 'notion.site', 'webflow.io', 'wixsite.com', 'blogspot.com',
                'workers.dev', 'streamlit.app', 'gradio.live', 'replit.app', 'repl.co', 'glitch.me', 'surge.sh'}
from .urlsafe import SafeFetcher, FetchError, UnsafeURL, normalize_url, registrable_domain


def add_source(c, tool_id, url, source_type, publisher, content_text=None, fetched=None, notes=None, actor="operator", http_status=None, accessed_at=None):
    """Register a source. Either pass the result of SafeFetcher.fetch (fetched=...) or text the operator
    captured manually (content_text, marked in notes). Official types must be on the tool's official domain
    or an operator-declared publisher domain (rule S-2): the check is on the registrable domain."""
    if source_type not in SOURCE_TYPES: raise ValidationError(f"unknown source_type {source_type}")
    if source_type == "AI_GENERATED_NOTE": raise ValidationError("AI notes are never sources (R5)")
    n = normalize_url(url)
    tool = c.execute("SELECT official_website_url FROM tool WHERE tool_id=?", (tool_id,)).fetchone()
    if not tool: raise ValidationError("no such tool")
    if source_type in OFFICIAL_TYPES:
        a = registrable_domain(urllib.parse.urlsplit(n).hostname)
        extra = {registrable_domain(u) for u in json.loads(
            c.execute("SELECT record_json FROM tool WHERE tool_id=?", (tool_id,)).fetchone()[0]).get("official_domains", [])}
        b = registrable_domain(urllib.parse.urlsplit(tool["official_website_url"]).hostname)
        if a in SHARED_HOSTS:  # a shared host proves nothing by domain: the URL path must be inside a declared vendor namespace
            prefixes = json.loads(c.execute("SELECT record_json FROM tool WHERE tool_id=?", (tool_id,)).fetchone()[0]).get("official_repo_prefixes", [])
            u = urllib.parse.urlsplit(n); hp = (u.hostname + u.path).lower()
            if not any(hp.startswith(x.lower()) for x in prefixes):
                raise ValidationError(f"{a} is a shared host; URL must start with a declared official_repo_prefixes entry (S-2)")
        elif a != b and a not in extra:
            raise ValidationError(f"official source domain {a} does not match tool domain {b} (S-2); declare it in official_domains if it is genuinely the vendor's")
    text = fetched["text"] if fetched else content_text
    if text is None: raise ValidationError("no content")
    sha = hashlib.sha256(text.encode()).hexdigest() if not fetched else fetched["sha256"]
    sid = next_id(c, "source", "SRC-", 4)
    c.execute("""INSERT INTO source(source_id,tool_id,url,final_url,source_type,publisher,accessed_at,http_status,reliability,
                 verification_status,content_hash,archive_ref,content_text,notes,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
              (sid, tool_id, n, fetched["final_url"] if fetched else n, source_type, publisher,
               fetched["retrieved_at"] if fetched else (accessed_at or now()),
               fetched["status"] if fetched else http_status, SOURCE_TYPES[source_type], "CHECKED",
               "sha256:" + sha, f"local-db:{sid}", text, notes, now()))
    audit(c, actor, "source.add", "source", sid, url=n, type=source_type, sha256=sha)
    return sid


def collect(c, tool_id, url, source_type, publisher, fetcher: SafeFetcher, actor="operator"):
    """Fetch with SSRF and robots protection. Failures are recorded as a BROKEN/INACCESSIBLE source row with no text
    so the failure itself is part of the research history; nothing is invented."""
    try:
        f = fetcher.fetch(url)
        return add_source(c, tool_id, url, source_type, publisher, fetched=f, actor=actor)
    except UnsafeURL as e:
        log(c, "WARN", "source.blocked_url", url=str(url)[:200], reason=str(e))
        raise
    except FetchError as e:
        status = "INACCESSIBLE" if e.kind in ("timeout", "network", "dns", "access_denied", "robots", "too_large") else "BROKEN"
        sid = next_id(c, "source", "SRC-", 4)
        n = normalize_url(url)
        c.execute("""INSERT INTO source(source_id,tool_id,url,source_type,publisher,accessed_at,reliability,verification_status,notes,created_at)
                     VALUES(?,?,?,?,?,?,?,?,?,?)""", (sid, tool_id, n, source_type, publisher, now(), SOURCE_TYPES[source_type], status, f"fetch failed: {e.kind}", now()))
        log(c, "WARN", "source.fetch_failed", url=n, kind=e.kind)
        audit(c, actor, "source.fetch_failed", "source", sid, kind=e.kind)
        return sid
