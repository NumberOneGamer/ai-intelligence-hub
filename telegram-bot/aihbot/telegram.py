"""Telegram transport: a thin Bot API client over urllib (standard library). Official docs: https://core.telegram.org/bots/api
Retry policy: bounded. HTTP 429 honours parameters.retry_after (capped); network errors and 5xx back off exponentially;
other 4xx never retry. The token appears only in the request URL and is stripped from every error."""
import json, logging, time, urllib.error, urllib.request
from .config import redact

log = logging.getLogger("aihbot.telegram")
API = "https://api.telegram.org"
NO_BLIND_RETRY = frozenset({"sendMessage"})


class TelegramError(Exception):
    def __init__(self, description, code=None, retry_after=None):
        super().__init__(description)
        self.description, self.code, self.retry_after = description, code, retry_after


class TelegramClient:
    def __init__(self, token, opener=None, max_retries=3, sleep=time.sleep, request_timeout=40, max_retry_after=30):
        self._token = token
        self.payments_enabled = False          # set by the app when Phase 5 is configured
        self._open = opener or (lambda req, timeout: urllib.request.urlopen(req, timeout=timeout))
        self.max_retries, self._sleep, self.request_timeout, self.max_retry_after = max_retries, sleep, request_timeout, max_retry_after

    def call(self, method, params=None, timeout=None):
        no_retry = method in {"answerPreCheckoutQuery", "refundStarPayment", "sendInvoice", "createChatInviteLink"}
        # sendMessage is not idempotent: after a timeout or a 5xx Telegram may already have delivered it, so a blind retry can
        # post twice (Phase 8 finding P8-F02). Only an explicit 429 (rejected before processing) is retried for it.
        only_429 = method in NO_BLIND_RETRY
        body = json.dumps(params or {}).encode()
        url = f"{API}/bot{self._token}/{method}"
        attempt = 0
        while True:
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
            try:
                with self._open(req, timeout or self.request_timeout) as r:
                    payload = json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                payload = self._read_error(e)
                err = TelegramError(redact(payload.get("description", f"HTTP {e.code}"), self._token), payload.get("error_code", e.code),
                                    (payload.get("parameters") or {}).get("retry_after"))
                if not no_retry and self._should_retry(err, attempt, only_429):
                    self._backoff(err, attempt); attempt += 1; continue
                raise err from None
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
                err = TelegramError("network error: " + redact(type(e).__name__, self._token), None)
                if not no_retry and not only_429 and attempt < self.max_retries:
                    self._backoff(err, attempt); attempt += 1; continue
                raise err from None
            if payload.get("ok"):
                return payload.get("result")
            err = TelegramError(redact(payload.get("description", "unknown error"), self._token), payload.get("error_code"), (payload.get("parameters") or {}).get("retry_after"))
            if not no_retry and self._should_retry(err, attempt, only_429):
                self._backoff(err, attempt); attempt += 1; continue
            raise err

    @staticmethod
    def _read_error(e):
        try:
            return json.loads(e.read().decode("utf-8"))
        except Exception:
            return {"description": f"HTTP {e.code}", "error_code": e.code}

    def _should_retry(self, err, attempt, only_429=False):
        if only_429:
            return attempt < self.max_retries and err.code == 429
        return attempt < self.max_retries and (err.code == 429 or (err.code is not None and err.code >= 500))

    def _backoff(self, err, attempt):
        delay = min(float(err.retry_after), self.max_retry_after) if err.retry_after else min(2 ** attempt, 8)
        log.warning("telegram call retry in %.1fs (attempt %d, code %s)", delay, attempt + 1, err.code)
        self._sleep(delay)

    # ---- Bot API methods used by the bot ----
    def get_me(self):
        return self.call("getMe")

    def get_updates(self, offset=None, timeout=30):
        p = {"timeout": timeout, "allowed_updates": ["message", "callback_query"], "limit": 50}
        if self.payments_enabled:
            p["allowed_updates"] = ["message", "callback_query", "pre_checkout_query", "chat_join_request", "chat_member"]
        if offset is not None:
            p["offset"] = offset
        return self.call("getUpdates", p, timeout=timeout + 10)

    def send_message(self, chat_id, text, reply_markup=None):
        p = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
        if reply_markup:
            p["reply_markup"] = reply_markup
        return self.call("sendMessage", p)

    def edit_message_text(self, chat_id, message_id, text, reply_markup=None):
        p = {"chat_id": chat_id, "message_id": message_id, "text": text, "disable_web_page_preview": True}
        if reply_markup:
            p["reply_markup"] = reply_markup
        return self.call("editMessageText", p)

    def answer_callback_query(self, callback_query_id, text=None):
        p = {"callback_query_id": callback_query_id}
        if text:
            p["text"] = text[:200]
        return self.call("answerCallbackQuery", p)

    def set_my_commands(self, commands):
        return self.call("setMyCommands", {"commands": [{"command": c, "description": d} for c, d in commands]})

    # ---- Phase 5 methods. Official docs: https://core.telegram.org/bots/payments-stars and https://core.telegram.org/bots/api ----
    def send_invoice(self, chat_id, title, description, payload, currency, prices):
        """sendInvoice for Telegram Stars: provider_token is empty and prices holds exactly one item."""
        if currency != "XTR" or len(prices) != 1:
            raise ValueError("Stars invoices need currency XTR and exactly one price item")
        return self.call("sendInvoice", {"chat_id": chat_id, "title": title, "description": description, "payload": payload,
                                         "provider_token": "", "currency": currency, "prices": prices, "start_parameter": "premium"})

    def answer_pre_checkout_query(self, query_id, ok, error_message=None):
        p = {"pre_checkout_query_id": query_id, "ok": bool(ok)}
        if not ok:
            p["error_message"] = (error_message or "This payment cannot be processed.")[:200]
        return self.call("answerPreCheckoutQuery", p, timeout=8)

    def refund_star_payment(self, user_id, telegram_payment_charge_id):
        return self.call("refundStarPayment", {"user_id": user_id, "telegram_payment_charge_id": telegram_payment_charge_id})

    def create_chat_invite_link(self, chat_id, name, expire_date):
        """Join-request links: creates_join_request=True (member_limit must then be omitted), so the backend approves each joiner by user id."""
        return self.call("createChatInviteLink", {"chat_id": chat_id, "name": name[:32], "expire_date": int(expire_date), "creates_join_request": True})

    def revoke_chat_invite_link(self, chat_id, invite_link):
        return self.call("revokeChatInviteLink", {"chat_id": chat_id, "invite_link": invite_link})

    def approve_chat_join_request(self, chat_id, user_id):
        return self.call("approveChatJoinRequest", {"chat_id": chat_id, "user_id": user_id})

    def decline_chat_join_request(self, chat_id, user_id):
        return self.call("declineChatJoinRequest", {"chat_id": chat_id, "user_id": user_id})

    def get_chat_member(self, chat_id, user_id):
        return self.call("getChatMember", {"chat_id": chat_id, "user_id": user_id})

    def ban_chat_member(self, chat_id, user_id):
        return self.call("banChatMember", {"chat_id": chat_id, "user_id": user_id, "revoke_messages": False})

    def unban_chat_member(self, chat_id, user_id):
        """only_if_banned: do nothing when the user is not banned. Ban + unban removes a member without a lasting ban."""
        return self.call("unbanChatMember", {"chat_id": chat_id, "user_id": user_id, "only_if_banned": True})
