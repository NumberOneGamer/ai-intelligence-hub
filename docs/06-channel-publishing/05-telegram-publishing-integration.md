# 05 Telegram publishing integration

Transport is the Phase 4 `TelegramClient` (official Bot API over urllib, bounded retries, `retry_after` honored,
token redacted from all errors). Phase 6 adds `aihpub.publisher.TelegramPublisher`:

- **sendMessage** with NO `parse_mode`: posts are plain text, so malformed Markdown/HTML cannot break a message and
  no escaping bugs can leak formatting entities. Message text is capped at 4096 characters by the body checks.
- **editMessageText** for corrections to bot-posted channel messages.
- **getMe + getChatMember** for channel health and posting-permission checks (`channels.health_check`).
- Outcome classification per send: SENT (message id returned), RETRYABLE (429/5xx after transport retries),
  UNCERTAIN (network error/timeout; Telegram may have accepted), PERMANENT (other 4xx, e.g. bot removed or not admin).
- The message id and channel id are stored on the target row, the publication timestamp on the publication.
- A final pre-send body re-validation runs inside the publisher, so even a tampered row cannot leak internal
  markers, secrets or Premium identifiers.
- Rate limits: the transport backs off per `retry_after` (capped); the worker adds its own exponential backoff
  between job attempts.

No media posts in Phase 6 (text posts only); media support is deferred. No sensitive internal metadata ever appears
in a post (claim ids, claim states, draft markers, config variable names, tokens, invite links).
