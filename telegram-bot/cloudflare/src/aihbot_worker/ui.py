"""Presentation primitives: replies, keyboards, pagination rows. Plain text only (no parse_mode), so user or content text can
never break entity parsing. Telegram limits (official Bot API docs, fetched 2026-11-30): message text 1-4096 characters,
callback_data 1-64 bytes."""
import re
from dataclasses import dataclass, field

MAX_TEXT = 4000            # margin under the 4096 limit
CALLBACK_RE = re.compile(r"^[A-Za-z0-9:_\-]{1,64}$")


@dataclass(frozen=True)
class Button:
    text: str
    data: str = None
    url: str = None

    def __post_init__(self):
        if (self.data is None) == (self.url is None):
            raise ValueError("button needs exactly one of data or url")
        if self.data is not None and (len(self.data.encode()) > 64 or not CALLBACK_RE.match(self.data)):
            raise ValueError(f"invalid callback_data: {self.data!r}")
        if self.url is not None and not self.url.startswith("https://"):
            raise ValueError("url buttons must be https")


# Telegram button colours (Bot API 9.4 `style`: primary=blue, success=green, danger=red) and plain static emoji.
# Static Unicode emoji only: no custom/animated emoji, so nothing here needs Telegram Premium. Applied centrally so the screens stay plain.
STYLE = {"Start exploring": "primary", "Discover tools": "primary", "Discover Tools": "primary", "Search": "primary", "Browse Categories": "primary",
         "Official website": "success", "Membership": "success", "Membership info": "success", "Premium preview": "success", "Premium Preview": "success",
         "Choose categories": "success", "Done": "success", "Help": "primary", "Delete my data": "danger", "Yes, delete my data": "danger"}
EMOJI = {"Start exploring": "\U0001F680", "Discover tools": "\U0001F50D", "Discover Tools": "\U0001F50D", "Search": "\U0001F50E", "Browse Categories": "\U0001F4C2",
         "Practical Workflows": "\U0001F6E0", "Free Resources": "\U0001F381", "Premium Preview": "\u2B50", "Membership": "\U0001F451", "Account": "\U0001F464",
         "Help & Support": "\U0001F4AC", "Official website": "\U0001F310", "Delete my data": "\U0001F5D1", "Yes, delete my data": "\U0001F5D1", "Home": "\U0001F3E0",
         "Back": "\u2B05\uFE0F", "Done": "\u2705", "Join the public channel": "\U0001F4E2", "Verify membership": "\u2705"}


def _btn(b):
    label = b.text
    d = {"text": (EMOJI.get(label, "") + " " + label if label in EMOJI else label)[:60]}
    if b.data is not None:
        d["callback_data"] = b.data
    else:
        d["url"] = b.url
    if label in STYLE:
        d["style"] = STYLE[label]
    return d


@dataclass(frozen=True)
class Reply:
    text: str
    keyboard: tuple = field(default_factory=tuple)   # rows of Button
    html: bool = False                              # True means the text is already Telegram HTML and is left as is

    def __post_init__(self):
        from . import fmt
        if not self.html:
            object.__setattr__(self, "text", fmt.screen(self.text))

    def markup(self):
        return {"inline_keyboard": [[_btn(b) for b in row] for row in self.keyboard]}


def fit(text, limit=MAX_TEXT):
    text = text.strip() or "(empty)"
    if len(text) <= limit:
        return text
    return text[: limit - 40].rstrip() + "\n\n[Shortened to fit a Telegram message]"


def cb(*parts):
    data = ":".join(str(p) for p in parts)
    if len(data.encode()) > 64:
        raise ValueError("callback too long")
    return data


def home_row():
    return [Button("Home", "h")]


def pager_row(make, page, pages):
    """make(page) -> callback string. Returns [] when there is a single page."""
    if pages <= 1:
        return []
    row = []
    if page > 1:
        row.append(Button("Prev", make(page - 1)))
    row.append(Button(f"{page}/{pages}", "x"))
    if page < pages:
        row.append(Button("Next", make(page + 1)))
    return row


def kb(*rows):
    return tuple(tuple(r) for r in rows if r)
