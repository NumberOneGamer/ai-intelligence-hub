"""Telegram transport: a thin Bot API client over urllib (standard library). Official docs: https://core.telegram.org/bots/api
Retry policy: bounded. HTTP 429 honours parameters.retry_after (capped); network errors and 5xx back off exponentially;
other 4xx never retry. The token appears only in the request URL and is stripped from every error."""
import json, logging, time, urllib.error, urllib.request
from .config import redact

log = logging.getLogger("aihbot.telegram")
API = "https://api.telegram.org"


class TelegramError(Exception):
    def __init__(self, description, code=None, retry_after=None):
        super().__init__(description)
        self.description, self.code, self.retry_after = description, code, retry_after


class TelegramClient:
    def __init__(self, token, opener=None, max_retries=3, sleep=time.sleep, request_timeout=40, max_retry_after=30):
        self._token = token
        self._open = opener or (lambda req, timeout: urllib.request.urlopen(req, timeout=timeout))
        self.max_retries, self._sleep, self.request_timeout, self.max_retry_after = max_retries, sleep, request_timeout, max_retry_after

    def call(self, method, params=None, timeout=None):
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
                if self._should_retry(err, attempt):
                    self._backoff(err, attempt); attempt += 1; continue
                raise err from None
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
                err = TelegramError("network error: " + redact(type(e).__name__, self._token), None)
                if attempt < self.max_retries:
                    self._backoff(err, attempt); attempt += 1; continue
                raise err from None
            if payload.get("ok"):
                return payload.get("result")
            err = TelegramError(redact(payload.get("description", "unknown error"), self._token), payload.get("error_code"), (payload.get("parameters") or {}).get("retry_after"))
            if self._should_retry(err, attempt):
                self._backoff(err, attempt); attempt += 1; continue
            raise err

    @staticmethod
    def _read_error(e):
        try:
            return json.loads(e.read().decode("utf-8"))
        except Exception:
            return {"description": f"HTTP {e.code}", "error_code": e.code}

    def _should_retry(self, err, attempt):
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
