"""Telegram sending for the publishing worker. Every send goes through the Phase 4 transport (TelegramClient), which
already honours 429 retry_after and bounded retries. This layer classifies the outcome honestly:

  SENT       Telegram accepted and returned a message id.
  RETRYABLE  rate limited or 5xx after the transport's retries; safe to try again later.
  UNCERTAIN  network error or timeout after the request may have reached Telegram; a blind resend risks a duplicate,
             so the target is preserved for operator reconciliation (brief 7.1). No exactly-once claim is made.
  PERMANENT  a 4xx such as bot removed, not admin, chat not found; retrying cannot help.

Posts are plain text: sendMessage is called without parse_mode, so no malformed Markdown/HTML can result (7.2).
Bodies are re-validated immediately before sending as a final safety net."""
from . import templates
from .states import PublishingError
from ._deps import BOT_DIR  # noqa: F401
from aihbot.telegram import TelegramError

SENT, RETRYABLE, UNCERTAIN, PERMANENT = "SENT", "RETRYABLE", "UNCERTAIN", "PERMANENT"


class TelegramPublisher:
    def __init__(self, client, premium_channel_id=""):
        self.client, self.premium_channel_id = client, premium_channel_id

    def send(self, channel_id, content_type, body):
        issues = templates.body_issues(content_type, body, self.premium_channel_id)
        if issues:
            return PERMANENT, None, "final pre-send body check failed: " + "; ".join(issues)
        try:
            result = self.client.send_message(channel_id, body)
        except TelegramError as e:
            if e.code is None:
                return UNCERTAIN, None, e.description
            if e.code == 429 or e.code >= 500:
                return RETRYABLE, None, e.description
            return PERMANENT, None, e.description
        mid = result.get("message_id") if isinstance(result, dict) else None
        if not isinstance(mid, int):
            return UNCERTAIN, None, "Telegram returned no message id"
        return SENT, mid, None

    def edit(self, channel_id, message_id, content_type, body):
        """Correct an already published message in place (editMessageText, supported for bot-posted channel messages)."""
        issues = templates.body_issues(content_type, body, self.premium_channel_id)
        if issues:
            raise PublishingError("final pre-edit body check failed: " + "; ".join(issues))
        try:
            self.client.edit_message_text(channel_id, message_id, body)
        except TelegramError as e:
            if e.code is None:
                return UNCERTAIN, e.description
            if e.code == 429 or e.code >= 500:
                return RETRYABLE, e.description
            return PERMANENT, e.description
        return SENT, None
