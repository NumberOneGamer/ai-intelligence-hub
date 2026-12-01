"""Strict callback_data parser. Anything that does not match the grammar is invalid (forged or stale). Parsing never touches the database."""
import re
from . import taxonomy
from .content import PRICING_FILTERS, RESOURCE_LABEL
from .users import PRICING_PREFS

SLUG = re.compile(r"^[a-z0-9][a-z0-9\-]{0,59}$")
TAG = re.compile(r"^[a-z0-9][a-z0-9\-]{0,39}$")
PID = re.compile(r"^[A-Za-z0-9_\-]{1,40}$")
MENUS = {"discover", "cats", "wf", "free", "prem", "mem", "acct", "help", "support", "terms"}
DISCOVER = {"featured", "recent", "free", "freemium", "oss", "recommended", "popular", "usecase"}


def _page(v):
    return int(v) if re.fullmatch(r"[1-9][0-9]{0,2}", v) else None


def _cat(v):
    return v if taxonomy.is_category(v) else None


def _catall(v):
    return v if v == "all" or taxonomy.is_category(v) else None


def _in(s):
    return lambda v: v if v in s else None


def _re(r):
    return lambda v: v if r.match(v) else None


GRAMMAR = {
    "h": [], "x": [],
    "m": [_in(MENUS)],
    "d": [_in(DISCOVER), _page],
    "u": [_re(TAG), _page],
    "c": [_cat, _in(set(PRICING_FILTERS)), _page],
    "t": [_re(SLUG)],
    "wl": [_catall, _page],
    "w": [_re(SLUG)],
    "r": [_in(set(RESOURCE_LABEL) | {"all"}), _page],
    "pl": [_page],
    "pv": [_re(PID)],
    "s": [_page],
    "v": [],
    "a": None,        # account actions handled below
}
ACCOUNT = {
    "cats": [], "price": [], "del": [], "delok": [], "main": [],
    "tc": [_cat], "sp": [_in(set(PRICING_PREFS))],
}


def parse(data):
    """Returns (verb, args tuple) or None when invalid. Values that are None after validation make the whole callback invalid."""
    if not isinstance(data, str) or not (1 <= len(data.encode("utf-8", "ignore")) <= 64):
        return None
    parts = data.split(":")
    verb, raw = parts[0], parts[1:]
    if verb == "a":
        if not raw or raw[0] not in ACCOUNT:
            return None
        validators = ACCOUNT[raw[0]]
        if len(raw) - 1 != len(validators):
            return None
        vals = [v(x) for v, x in zip(validators, raw[1:])]
        return ("a", (raw[0], *vals)) if all(v is not None for v in vals) else None
    validators = GRAMMAR.get(verb)
    if validators is None or len(raw) != len(validators):
        return None
    vals = [v(x) for v, x in zip(validators, raw)]
    if any(v is None for v in vals):
        return None
    return verb, tuple(vals)
