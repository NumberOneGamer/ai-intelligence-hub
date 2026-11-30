# 10 Channel configuration and security

## Configuration
Env-only (`publishing/publishing.env.example`): bot token, public channel id (-100... or @username), Premium channel
id (-100... numeric only), admin Telegram ids, editorial timezone, worker/retry settings, DB path, log level.
Validated on startup (`PubConfig.validate`); malformed ids are errors, missing channels block only their own
audience. No hardcoded permanent invite links; no secrets in git; the Premium channel id is masked in every admin
and log view.

## Security controls
- Backend-only publishing authorization: approval/schedule/publish require a human id on `AIH_ADMIN_USER_IDS`
  (the existing trusted Telegram identity mechanism; usernames and client roles are never trusted).
- Strict audience validation with block-on-invalid; Premium can never be routed to the public channel.
- Approval enforcement bound to version + live body hash + audience at send time.
- Plain-text posts (no parse_mode), 4096-char cap, control-character stripping.
- Body checks block: token-shaped strings, invite links, internal claim references, claim states, draft markers,
  config variable names, the Premium channel id.
- Secret redaction in history metadata (`history.scrub` drops token/link/payload/channel_id keys and redacts values).
- Append-only history (UPDATE/DELETE triggers); idempotency and retry controls per document 08.
- Refused admin actions are audited (`UNAUTHORIZED_ADMIN_ACTION`).
- Health checks (`channels.health_check`) verify bot identity and posting rights per channel without side effects.

## Threat handling (brief 13.1)
Telegram outage (retryable, then FAILED), bot removed / missing admin rights (PERMANENT, surfaced in failures),
invalid channel config (startup error or blocked audience), rate limiting (transport backoff + job backoff), network
timeout (UNCERTAIN, reconcile), DB outage (worker transaction rolls back; job stays QUEUED), duplicate job execution
(atomic claim), partial multi-channel (per-target truth), revoked approval / changed content after scheduling
(job CANCELLED, back to review).
