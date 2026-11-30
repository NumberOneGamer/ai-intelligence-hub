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


@dataclass(frozen=True)
class Reply:
    text: str
    keyboard: tuple = field(default_factory=tuple)   # rows of Button

    def markup(self):
        return {"inline_keyboard": [[({"text": b.text[:60], "callback_data": b.data} if b.data is not None else {"text": b.text[:60], "url": b.url}) for b in row] for row in self.keyboard]}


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
