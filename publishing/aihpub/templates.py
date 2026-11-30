"""Per-content-type post templates and body quality checks (brief section 7.3). Posts are plain text: no parse_mode
is ever sent to Telegram, so malformed Markdown/HTML cannot break a message. Professional, concise, global English;
no fabricated statistics; no internal metadata (claim ids, claim states, MISSING markers, draft headers)."""
import re
from aihbot.config import redact  # noqa: F401  (reused token-shaped-string detector via redact)

MAX_LEN = 4096  # Telegram message text limit

# Required section labels per type (headline, intro, body, takeaways, sources, CTA, disclosure as applicable).
REQUIRED_SECTIONS = {
    "TOOL_DISCOVERY": ["What it is", "Why it matters", "Key takeaways", "Source", "Free to explore"],
    "PRACTICAL_WORKFLOW": ["The problem", "The workflow", "Key takeaways", "Source", "Try it"],
    "TOOL_COMPARISON": ["The question", "Compared", "Key takeaways", "Sources", "Full comparison"],
    "AI_PRODUCT_UPDATE": ["What changed", "Why it matters", "Source", "More"],
    "FREE_RESOURCE": ["What it is", "Free terms", "Key takeaways", "Source", "Get it"],
    "TUTORIAL": ["Goal", "Steps", "Key takeaways", "Source", "Try it"],
    "WEEKLY_DIGEST": ["This week", "Key takeaways", "Sources", "More"],
    "PREMIUM_RESEARCH_BRIEF": ["Summary", "Findings", "Key takeaways", "Sources", "Methodology"],
}

# Internal markers that must never appear in a public message.
_FORBIDDEN_PATTERNS = [
    (re.compile(r"\[CLM-\d{4,}"), "internal claim reference"),
    (re.compile(r"\bPROPOSED\b|\bDRAFT_UNPUBLISHED\b|\bSUPERSEDED\b"), "internal claim or editorial state"),
    (re.compile(r"MISSING \(|MISSING:"), "unresolved draft marker"),
    (re.compile(r"<!--"), "draft header comment"),
    (re.compile(r"(?:bot)?\d{5,}:[A-Za-z0-9_-]{30,}"), "bot-token-shaped string"),
    (re.compile(r"https://t\.me/(?:\+|joinchat/)"), "Telegram invite link"),
    (re.compile(r"AIH_[A-Z_]+"), "internal configuration variable"),
]
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def body_issues(content_type, body, premium_channel_id=""):
    """Quality and safety problems with a post body. Empty list = the body may be published."""
    issues = []
    if content_type not in REQUIRED_SECTIONS:
        return [f"unknown content type {content_type!r}"]
    if not isinstance(body, str) or not body.strip():
        return ["body is empty"]
    if len(body) > MAX_LEN:
        issues.append(f"body exceeds the Telegram {MAX_LEN}-character limit")
    if _CONTROL.search(body):
        issues.append("body contains control characters")
    for label in REQUIRED_SECTIONS[content_type]:
        if f"{label}:" not in body:
            issues.append(f"missing required section {label!r}")
    for rx, why in _FORBIDDEN_PATTERNS:
        if rx.search(body):
            issues.append(f"body contains {why}")
    if premium_channel_id and premium_channel_id in body:
        issues.append("body exposes the Premium channel identifier")
    if redact(body) != body:
        issues.append("body contains a token-shaped string")
    return issues


def scaffold(content_type, title, facts, sources, cta, disclosure=""):
    """Build a plain-text post body from verified facts. `facts` maps section label -> text; `sources` is the source
    reference text; `cta` fills the closing call-to-action section. The editor owns the result; AI assistance stops
    at drafting and a human must approve before anything here is published."""
    if content_type not in REQUIRED_SECTIONS:
        raise ValueError(f"unknown content type {content_type!r}")
    cta_labels = {"Free to explore", "Try it", "Get it", "More", "Full comparison"}
    parts = [title.strip(), ""]
    for label in REQUIRED_SECTIONS[content_type]:
        if label.lower().startswith("source"):
            text = sources
        elif label in cta_labels:
            text = cta
        else:
            text = facts.get(label, "")
        parts.append(f"{label}: {text}".rstrip())
        parts.append("")
    if disclosure:
        parts.append(disclosure.strip())
    return "\n".join(parts).strip()[:MAX_LEN]
