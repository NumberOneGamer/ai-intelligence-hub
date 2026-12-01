"""Content-bot dispatcher (async port of aihbot/handlers.py). Routes message and callback updates to Screens. No business logic here.
Errors: a D1Error propagates (the webhook answers 5xx and Telegram retries). A Telegram 403 marks the user blocked; a permanent send
error is swallowed (retrying cannot help); a transient Telegram error propagates so the update is retried."""
import re
import time
from collections import defaultdict, deque

from . import callbacks
from .config import redact
from .telegram import TelegramError
from .ui import Reply
from .users import valid_user_id

MAX_INPUT_CHARS = 500

COMMANDS = {
    "start": "Welcome and main menu", "help": "How to use the bot", "search": "Search AI tools", "categories": "Browse categories",
    "workflows": "Practical workflows", "free": "Free resources", "premium": "Premium previews", "membership": "Membership information",
    "account": "Your preferences and data", "support": "Get support", "terms": "How the service works", "paysupport": "Payment help",
}
_CMD = re.compile(r"^/([A-Za-z0-9_]{1,32})(?:@([A-Za-z0-9_]{3,64}))?(?:\s+(.*))?$", re.S)


def bot_commands():
    return list(COMMANDS.items())


class RateLimiter:
    """Per-isolate only (a Worker has no shared memory): a courtesy limiter, not a security control. Telegram itself rate-limits users."""

    def __init__(self, max_events=10, per_seconds=10.0, clock=time.monotonic):
        self.max, self.per, self.clock = max_events, per_seconds, clock
        self.events = defaultdict(deque)

    def allow(self, key):
        now = self.clock(); q = self.events[key]
        while q and now - q[0] > self.per:
            q.popleft()
        if len(q) >= self.max:
            return False
        q.append(now)
        if len(self.events) > 5000:
            for k in [k for k, v in self.events.items() if not v][:2500]:
                self.events.pop(k, None)
        return True


class Dispatcher:
    def __init__(self, client, screens, users, flushables=(), bot_username=None, limiter=None, gate=None):
        self.client, self.screens, self.users = client, screens, users
        self.gate = gate                                     # optional public-channel membership gate (gate.Gate)
        self.flushables = flushables                         # objects with async statements(): analytics, nav
        self.bot_username = (bot_username or "").lower()
        self.limiter = limiter or RateLimiter()

    async def flush(self, db):
        stmts = []
        for f in self.flushables:
            stmts.extend(await f.statements())
        if stmts:
            await db.batch(stmts)

    # ---- messages ----
    async def handle_message(self, m, cmd_override=None):
        chat, frm = m.get("chat"), m.get("from")
        if not isinstance(chat, dict) or not isinstance(frm, dict):
            return None
        uid, cid = frm.get("id"), chat.get("id")
        if chat.get("type") != "private" or not valid_user_id(uid) or cid != uid or frm.get("is_bot"):
            return None
        text = m.get("text")
        if not isinstance(text, str):
            return await self._send(cid, uid, Reply("I can read text messages only. Try /help.", ()))
        if not self.limiter.allow(uid):
            return None
        if len(text) > MAX_INPUT_CHARS:
            return await self._send(cid, uid, Reply("That message is too long. Please send a short search or use the menu. /help", ()))
        user, is_new = await self.users.touch(uid)
        blocked = await self._gate_text(uid, text)
        if blocked is not None:
            return await self._send(cid, uid, blocked)
        reply = await self._safe(self._route_text(uid, text, is_new))
        return reply

    async def _gate_text(self, uid, text):
        """None = allowed. Otherwise the join/verify screen. Runs on every message, so leaving the channel blocks the user again."""
        if self.gate is None or not self.gate.enabled:
            return None
        m = _CMD.match(text.strip())
        if m:
            target = (m.group(2) or "").lower()
            if target and self.bot_username and target != self.bot_username:
                return None
            if m.group(1).lower() in _gate_exempt():
                return None
        state = await self.gate.check(uid)
        return None if state == "member" else self.gate.screen(state)

    async def _route_text(self, uid, text, is_new):
        text = text.strip()
        m = _CMD.match(text)
        s = self.screens
        if not m:
            return await s.search(uid, text)
        cmd, target, args = m.group(1).lower(), (m.group(2) or "").lower(), (m.group(3) or "").strip()
        if target and self.bot_username and target != self.bot_username:
            return None                         # addressed to another bot
        if cmd not in COMMANDS:
            return await s.unknown_command(uid)
        table = {"start": lambda: s.start(uid, is_new), "help": lambda: s.help(uid), "categories": lambda: s.categories(uid),
                 "workflows": lambda: s.workflow_list(uid, "all", 1), "free": lambda: s.free_menu(uid), "premium": lambda: s.premium_list(uid, 1),
                 "membership": lambda: s.membership(uid), "account": lambda: s.account(uid), "support": lambda: s.support_screen(uid),
                 "terms": lambda: s.terms(uid), "paysupport": lambda: s.paysupport(uid),
                 "search": (lambda: s.search(uid, args)) if args else (lambda: _async_value(Reply("What are you looking for? Example: /search free image generators", ())))}
        return await table[cmd]()

    # ---- callbacks ----
    async def handle_callback(self, q):
        qid, frm, msg = q.get("id"), q.get("from"), q.get("message")
        if not isinstance(frm, dict) or not isinstance(msg, dict):
            return None
        uid = frm.get("id")
        cid = (msg.get("chat") if isinstance(msg.get("chat"), dict) else {}).get("id")
        mid = msg.get("message_id")
        if not isinstance(qid, str) or not valid_user_id(uid):
            return None
        if not self.limiter.allow(uid):
            await self._answer(qid, self.screens.rate_limited()); return None
        if not (isinstance(cid, int) and isinstance(mid, int) and cid == uid):
            await self._answer(qid); return None
        parsed = callbacks.parse(q.get("data"))
        if parsed is not None and parsed[0] == "v":
            return await self._verify(qid, cid, mid, uid)
        await self._answer(qid)
        await self.users.touch(uid)
        if parsed is not None and self.gate is not None and self.gate.enabled and not _gate_exempt_cb(parsed):
            state = await self.gate.check(uid)
            if state != "member":
                return (cid, mid, uid, self.gate.screen(state))
        if parsed is None:
            reply = await self.screens.invalid_callback(uid)
        else:
            reply = await self._safe(self._route_callback(uid, *parsed))
        return (cid, mid, uid, reply)

    async def _verify(self, qid, cid, mid, uid):
        """Verify button: re-check membership. Member: show the welcome screen. Not yet: say so and keep the join screen (retry any time)."""
        if self.gate is None or not self.gate.enabled:
            await self._answer(qid); return None
        state = await self.gate.check(uid)
        await self.users.touch(uid)
        if state == "member":
            await self._answer(qid, "Verified. Welcome!")
            return (cid, mid, uid, await self._safe(self.screens.start(uid, False)))
        await self._answer(qid, "Not a member yet. Join the channel, then press Verify." if state == "not_member"
                           else "Could not verify right now. Press Verify to try again.")
        return (cid, mid, uid, self.gate.screen(state))

    async def _route_callback(self, uid, verb, a):
        s = self.screens
        if verb == "h": return await s.home(uid, from_button=True)
        if verb == "x": return None
        if verb == "m": return await s.menu(uid, a[0])
        if verb == "d": return await s.discover(uid, a[0], a[1])
        if verb == "u": return await s.use_case(uid, a[0], a[1])
        if verb == "c": return await s.category(uid, a[0], a[1], a[2])
        if verb == "t": return await s.tool(uid, a[0])
        if verb == "wl": return await s.workflow_list(uid, a[0], a[1])
        if verb == "w": return await s.workflow(uid, a[0])
        if verb == "r": return await s.resources(uid, a[0], a[1])
        if verb == "pl": return await s.premium_list(uid, a[0])
        if verb == "pv": return await s.preview(uid, a[0])
        if verb == "s": return await s.search_page(uid, a[0])
        if verb == "a": return await s.account_action(uid, a)
        return await s.invalid_callback(uid)

    async def _safe(self, coro):
        """Handler logic errors become the generic error screen. A D1 failure is NOT swallowed: it must reach the webhook so Telegram retries."""
        from .db import D1Error
        try:
            return await coro
        except (D1Error, TelegramError):
            raise
        except Exception as e:                         # noqa: BLE001 - one bad update must not wedge the bot
            print("handler error: %s" % redact(repr(e))[:200])
            return await self.screens.error()

    async def _answer(self, qid, text=None):
        try:
            await self.client.answer_callback_query(qid, text)
        except TelegramError as e:
            if e.transient:
                raise

    async def send_reply(self, cid, uid, reply):
        return await self._send(cid, uid, reply)

    async def _send(self, cid, uid, reply):
        if reply is None:
            return None
        try:
            await self.client.send_message(cid, reply.text, reply.markup() if reply.keyboard else None,
                                           _mode(reply))
        except TelegramError as e:
            await self._after_send_error(uid, e)

    async def edit_or_send(self, cid, mid, uid, reply):
        if reply is None:
            return None
        try:
            await self.client.edit_message_text(cid, mid, reply.text, reply.markup() if reply.keyboard else None,
                                               _mode(reply))
        except TelegramError as e:
            if e.code == 400 and "not modified" in (e.description or "").lower():
                return None
            if e.code in (400, 404):               # message too old or deleted: send a fresh one
                return await self._send(cid, uid, reply)
            await self._after_send_error(uid, e)

    async def _after_send_error(self, uid, e):
        if e.code == 403:                           # user blocked the bot
            await self.users.mark_blocked(uid)
            return
        if e.transient:
            raise e                                 # Telegram or network trouble: let the update be retried


async def _async_value(v):
    return v


def _mode(reply):
    """parse_mode for one reply: HTML only when the text really is valid Telegram HTML (so a bad value can never break a send)."""
    from . import fmt
    return "HTML" if fmt.validate(reply.text) else None


def _gate_exempt():
    from .gate import EXEMPT_COMMANDS
    return EXEMPT_COMMANDS


def _gate_exempt_cb(parsed):
    from .gate import EXEMPT_MENUS
    verb, a = parsed
    return verb == "x" or (verb == "m" and a[0] in EXEMPT_MENUS)
