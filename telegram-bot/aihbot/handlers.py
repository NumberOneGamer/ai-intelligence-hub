"""Dispatcher: routes Telegram updates to Screens. It validates input shape, rate limits, and handles transport errors.
No business logic here."""
import logging, re, sqlite3, time
from collections import deque, defaultdict
from . import callbacks
from .telegram import TelegramError
from .ui import Reply
from .users import valid_user_id
from .config import redact

log = logging.getLogger("aihbot.handlers")
MAX_INPUT_CHARS = 500

# Registry of IMPLEMENTED commands only. setMyCommands is built from this list.
COMMANDS = {
    "start": "Welcome and main menu", "help": "How to use the bot", "search": "Search AI tools", "categories": "Browse categories",
    "workflows": "Practical workflows", "free": "Free resources", "premium": "Premium previews", "membership": "Membership information",
    "account": "Your preferences and data", "support": "Get support", "terms": "How the service works", "paysupport": "Payment help",
}
_CMD = re.compile(r"^/([A-Za-z0-9_]{1,32})(?:@([A-Za-z0-9_]{3,64}))?(?:\s+(.*))?$", re.S)


def bot_commands():
    return list(COMMANDS.items())


class RateLimiter:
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
        if len(self.events) > 20000:                  # bound memory
            for k in [k for k, v in self.events.items() if not v][:10000]:
                self.events.pop(k, None)
        return True


class Dispatcher:
    def __init__(self, client, screens, users, bot_username=None, limiter=None):
        self.client, self.screens, self.users = client, screens, users
        self.bot_username = (bot_username or "").lower()
        self.limiter = limiter or RateLimiter()

    # ---- entry point ----
    def handle_update(self, update):
        try:
            if not isinstance(update, dict):
                return
            if "callback_query" in update:
                self._callback(update["callback_query"])
            elif "message" in update:
                self._message(update["message"])
        except TelegramError as e:
            log.warning("telegram error while handling update: code=%s", e.code)
        except Exception as e:                                     # never let one update stop the bot
            log.error("update failed: %s", redact(repr(e)))

    # ---- messages ----
    def _message(self, m):
        if not isinstance(m, dict):
            return
        chat, frm = m.get("chat"), m.get("from")
        if not isinstance(chat, dict) or not isinstance(frm, dict):
            return
        uid, cid = frm.get("id"), chat.get("id")
        if chat.get("type") != "private" or not valid_user_id(uid) or cid != uid or frm.get("is_bot"):
            return
        text = m.get("text")
        if not isinstance(text, str):
            self._send(cid, uid, Reply("I can read text messages only. Try /help.", ()), safe=True); return
        if not self.limiter.allow(uid):
            return
        if len(text) > MAX_INPUT_CHARS:
            self._send(cid, uid, Reply("That message is too long. Please send a short search or use the menu. /help", ()), safe=True); return
        if self.users.is_blocked(uid):
            self.users.touch(uid)               # a user who writes again is active again
        user, is_new = self.users.touch(uid)
        reply = self._safe(lambda: self._route_text(uid, text, is_new), uid)
        self._send(cid, uid, reply)

    def _route_text(self, uid, text, is_new):
        text = text.strip()
        m = _CMD.match(text)
        if not m:
            return self.screens.search(uid, text)
        cmd, target, args = m.group(1).lower(), (m.group(2) or "").lower(), (m.group(3) or "").strip()
        if target and self.bot_username and target != self.bot_username:
            return None                         # addressed to another bot
        if cmd not in COMMANDS:
            return self.screens.unknown_command(uid)
        s = self.screens
        return {"start": lambda: s.start(uid, is_new), "help": lambda: s.help(uid), "categories": lambda: s.categories(uid),
                "workflows": lambda: s.workflow_list(uid, "all", 1), "free": lambda: s.free_menu(uid), "premium": lambda: s.premium_list(uid, 1),
                "membership": lambda: s.membership(uid), "account": lambda: s.account(uid), "support": lambda: s.support_screen(uid),
                "terms": lambda: s.terms(uid), "paysupport": lambda: s.paysupport(uid),
                "search": lambda: s.search(uid, args) if args else Reply("What are you looking for? Example: /search free image generators", ())}[cmd]()

    # ---- callbacks ----
    def _callback(self, q):
        if not isinstance(q, dict):
            return
        qid, frm, msg = q.get("id"), q.get("from"), q.get("message")
        if not isinstance(frm, dict) or not isinstance(msg, dict):
            return
        uid, cid, mid = frm.get("id"), (msg.get("chat") if isinstance(msg.get("chat"), dict) else {}).get("id"), msg.get("message_id")
        if not isinstance(qid, str) or not valid_user_id(uid):
            return
        if not self.limiter.allow(uid):
            self._answer(qid, self.screens.rate_limited()); return
        if not (isinstance(cid, int) and isinstance(mid, int) and cid == uid):
            self._answer(qid); return
        parsed = callbacks.parse(q.get("data"))
        self._answer(qid)
        user, is_new = self.users.touch(uid)
        if parsed is None:
            reply = self.screens.invalid_callback(uid)
        else:
            reply = self._safe(lambda: self._route_callback(uid, *parsed), uid)
        self._edit_or_send(cid, mid, uid, reply)

    def _route_callback(self, uid, verb, a):
        s = self.screens
        if verb == "h": return s.home(uid, from_button=True)
        if verb == "x": return None
        if verb == "m": return s.menu(uid, a[0])
        if verb == "d": return s.discover(uid, a[0], a[1])
        if verb == "u": return s.use_case(uid, a[0], a[1])
        if verb == "c": return s.category(uid, a[0], a[1], a[2])
        if verb == "t": return s.tool(uid, a[0])
        if verb == "wl": return s.workflow_list(uid, a[0], a[1])
        if verb == "w": return s.workflow(uid, a[0])
        if verb == "r": return s.resources(uid, a[0], a[1])
        if verb == "pl": return s.premium_list(uid, a[0])
        if verb == "pv": return s.preview(uid, a[0])
        if verb == "s": return s.search_page(uid, a[0])
        if verb == "a": return s.account_action(uid, a)
        return s.invalid_callback(uid)

    # ---- helpers ----
    def _safe(self, fn, uid):
        try:
            return fn()
        except sqlite3.Error as e:
            log.error("database error: %s", redact(repr(e))); return self.screens.error(uid)
        except Exception as e:
            log.error("handler error: %s", redact(repr(e))); return self.screens.error(uid)

    def _answer(self, qid, text=None):
        try:
            self.client.answer_callback_query(qid, text)
        except TelegramError as e:
            log.warning("answerCallbackQuery failed: code=%s", e.code)

    def _send(self, cid, uid, reply, safe=False):
        if reply is None:
            return
        try:
            self.client.send_message(cid, reply.text, reply.markup() if reply.keyboard else None)
        except TelegramError as e:
            self._after_send_error(uid, e)

    def _edit_or_send(self, cid, mid, uid, reply):
        if reply is None:
            return
        try:
            self.client.edit_message_text(cid, mid, reply.text, reply.markup() if reply.keyboard else None)
        except TelegramError as e:
            if e.code == 400 and "not modified" in e.description.lower():
                return
            if e.code in (400, 404):               # message too old or deleted: send a fresh one
                self._send(cid, uid, reply); return
            self._after_send_error(uid, e)

    def _after_send_error(self, uid, e):
        if e.code == 403:                           # user blocked the bot
            try: self.users.mark_blocked(uid)
            except sqlite3.Error: pass
        log.warning("send failed: code=%s", e.code)
