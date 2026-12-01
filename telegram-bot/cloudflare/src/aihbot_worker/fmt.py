"""Telegram message formatting: HTML parse mode, built so that no tool name, URL or claim can break the markup.

Every value that comes from data goes through esc() before it is placed in a message; the tags are added only here.
Telegram's HTML subset is small (https://core.telegram.org/bots/api#html-style): b, i, u, s, code, pre, a, blockquote.
Nothing else is emitted, and validate() refuses anything else, so a bad value can never make Telegram reject a message.
"""
import html
import re

TAGS = ("b", "i", "u", "s", "code", "pre", "a", "blockquote")
_TAG_RE = re.compile(r"</?([a-z]+)((?:\s[^<>]*)?)>")
_ALLOWED = set(TAGS)


def esc(value):
    """Escape text for a text node: & < > only. Quotes are escaped too, so the same string is safe inside an attribute."""
    return html.escape("" if value is None else str(value), quote=True)


def b(value):
    return "<b>%s</b>" % esc(value)


def i(value):
    return "<i>%s</i>" % esc(value)


def code(value):
    return "<code>%s</code>" % esc(value)


def quote(value):
    return "<blockquote>%s</blockquote>" % esc(value)


def link(url, label=None):
    return '<a href="%s">%s</a>' % (esc(url), esc(label if label is not None else url))


def validate(text):
    """True when every tag is one of Telegram's, closed in order. Used before sending and in tests."""
    stack = []
    for m in _TAG_RE.finditer(text):
        name = m.group(1)
        if name not in _ALLOWED:
            return False
        if m.group(0).startswith("</"):
            if not stack or stack[-1] != name:
                return False
            stack.pop()
        else:
            stack.append(name)
    # any '<' left that is not part of a well-formed tag means something was not escaped
    stripped = _TAG_RE.sub("", text)
    if "<" in stripped or ">" in stripped:
        return False
    if re.search(r"&(?!(amp|lt|gt|quot|#\d+|#x[0-9a-fA-F]+);)", stripped):
        return False
    return not stack


TITLE_EMOJI = {"start": "👋", "welcome": "👋", "discover tools": "🧭", "popular categories": "🗂", "pick a use case": "🧩",
               "search": "🔎", "results": "🔎", "practical workflows": "🧩", "workflow": "🧩", "free resources": "🆓",
               "premium preview": "🔒", "membership": "🎟", "your account": "👤", "account": "👤", "support": "💬",
               "payment support": "💳", "how the service works": "📄", "ai intelligence hub": "🤖", "recommended": "⭐",
               "categories": "🗂", "tools": "🧰", "ai intelligence hub help": "🧭"}


def screen(text, emoji=None, limit=3900):
    """Plain text into Telegram HTML: escapes every value, bolds the title line and short 'Label:' lines, turns '- ' into
    bullets, and puts one plain Unicode emoji in front of the title. The words themselves are never changed."""
    lines = ("" if text is None else str(text)).strip().split("\n")
    out = []
    for idx, raw in enumerate(lines):
        ln = raw.rstrip()
        if not ln:
            out.append("")
        elif idx == 0:
            key = ln.split(":")[0].strip().lower()
            icon = emoji if emoji is not None else TITLE_EMOJI.get(key, "✨")
            title = "<b>" + esc(ln) + "</b>"
            out.append((icon + " " + title) if icon else title)
        elif ln.startswith("- "):
            out.append("• " + esc(ln[2:]))
        elif ln.endswith(":") and len(ln) <= 40:
            out.append("<b>" + esc(ln) + "</b>")
        else:
            out.append(esc(ln))
    return truncate("\n".join(out), limit)


def truncate(text, limit=3900):
    """Cut to `limit` characters without leaving a half tag: cut at the last tag boundary outside a tag, then close what is open."""
    if len(text) <= limit:
        return text
    cut = text[:limit]
    stack = []
    for m in _TAG_RE.finditer(cut):
        name = m.group(1)
        if m.group(0).startswith("</"):
            if stack and stack[-1] == name:
                stack.pop()
        else:
            stack.append(name)
    if "<" in _TAG_RE.sub("", cut):                     # a tag started but never closed inside the window
        cut = cut[: cut.rfind("<")]
    cut = cut.rstrip()
    closers = "".join("</%s>" % t for t in reversed(stack))
    while len(cut) + len(closers) > limit and cut:
        cut = cut[:-1].rstrip()
    return cut + closers
