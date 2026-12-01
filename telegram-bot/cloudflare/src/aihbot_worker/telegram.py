"""Telegram Bot API client for the Worker. HTTP is injected (`post(url, body_dict) -> (status, text)`) so tests need no network.
The token is only ever placed in the request URL and never logged or put in an exception message."""
import json
from .config import redact


class TelegramError(Exception):
    def __init__(self, code, description=""):
        super().__init__("telegram error %s" % code)
        self.code, self.description = code, redact(description)[:200]

    @property
    def transient(self):
        return self.code in (429, 500, 502, 503, 504, 0)


class TelegramClient:
    def __init__(self, token, post, base="https://api.telegram.org"):
        self._token, self._post, self._base = token, post, base.rstrip("/")

    async def call(self, method, params=None):
        try:
            status, text = await self._post("%s/bot%s/%s" % (self._base, self._token, method), params or {})
        except Exception:                                   # network failure: message deliberately has no URL (the URL holds the token)
            raise TelegramError(0, "network error") from None
        try:
            data = json.loads(text)
        except ValueError:
            raise TelegramError(status or 0, "non-JSON response") from None
        if not data.get("ok"):
            raise TelegramError(data.get("error_code", status), str(data.get("description", "")))
        return data.get("result")

    async def send_message(self, chat_id, text, reply_markup=None, parse_mode=None):
        p = {"chat_id": chat_id, "text": text[:4000], "disable_web_page_preview": True}
        if reply_markup:
            p["reply_markup"] = reply_markup
        if parse_mode:
            p["parse_mode"] = parse_mode
        return await self.call("sendMessage", p)

    async def answer_pre_checkout(self, query_id, ok, error_message=None):
        p = {"pre_checkout_query_id": query_id, "ok": bool(ok)}
        if not ok:
            p["error_message"] = (error_message or "Payment could not be verified.")[:200]
        return await self.call("answerPreCheckoutQuery", p)

    async def edit_message_text(self, chat_id, message_id, text, reply_markup=None, parse_mode=None):
        p = {"chat_id": chat_id, "message_id": message_id, "text": text[:4000], "disable_web_page_preview": True}
        if reply_markup:
            p["reply_markup"] = reply_markup
        if parse_mode:
            p["parse_mode"] = parse_mode
        return await self.call("editMessageText", p)

    async def answer_callback_query(self, callback_query_id, text=None):
        p = {"callback_query_id": callback_query_id}
        if text:
            p["text"] = text[:200]
        return await self.call("answerCallbackQuery", p)

    async def set_my_commands(self, commands):
        return await self.call("setMyCommands", {"commands": [{"command": c, "description": d} for c, d in commands]})

    async def refund_star_payment(self, user_id, charge_id):
        return await self.call("refundStarPayment", {"user_id": user_id, "telegram_payment_charge_id": charge_id})

    async def delete_message(self, chat_id, message_id):
        return await self.call("deleteMessage", {"chat_id": chat_id, "message_id": message_id})

    async def send_invoice(self, chat_id, params):
        # Stars: provider_token must be empty, currency XTR, exactly one price item.
        return await self.call("sendInvoice", dict(params, chat_id=chat_id, provider_token=""))


def worker_http_post(fetch):
    """Adapter for the Workers `fetch` (from `workers import fetch`)."""
    async def post(url, body):
        resp = await fetch(url, method="POST", headers={"content-type": "application/json"}, body=json.dumps(body))
        return resp.status, await resp.text()
    return post
