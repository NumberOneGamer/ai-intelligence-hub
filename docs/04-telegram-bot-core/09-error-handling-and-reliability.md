# 09 - Error Handling and Reliability

Status: Phase 4 | Code: `telegram.py`, `handlers.py`, `app.py`, `logsetup.py`

| Failure | Behaviour | Test |
| --- | --- | --- |
| Invalid or unknown command | Short message plus help | Commands |
| Invalid, forged or expired callback | "no longer valid" plus Home, nothing executed | CallbackGrammar, Navigation |
| Database error | Generic "Something went wrong" reply, details to the log only, bot keeps running | Resilience |
| Unexpected exception in a handler | Same generic reply, loop continues | Resilience |
| Telegram 429 | Wait `retry_after` (capped at 30 s), retry, at most 3 retries | Client |
| Telegram 5xx or network error or timeout | Exponential wait (1, 2, 4 s, max 8), at most 3 retries, then error | Client |
| Telegram 4xx other | No retry | Client |
| 403 on send (user blocked the bot) | User marked BLOCKED, reactivated when they write again | Resilience |
| editMessageText "not modified" | Ignored | Navigation |
| editMessageText message missing | New message sent | Navigation |
| Many requests from one user | More than 10 actions in 10 seconds are ignored, callbacks get a short answer | Resilience |
| getUpdates failing repeatedly | After 8 consecutive failures the process exits with code 1 so a supervisor restarts it. No infinite retry loop inside a call | Runner |
| SIGINT or SIGTERM | Stop flag set, current batch finishes, exit code 0 | Runner |
| Missing or malformed token | Configuration error, exit code 2, message never contains the token | ConfigAndSecrets |
| LLM provider down | Not applicable: the bot makes no LLM call and needs none to show approved content | by design |

## Logging

JSON lines on stderr: timestamp, level, logger, message. A filter removes the token and anything shaped like one. Handlers log error classes and Telegram error codes, never message text, search text or user ids. Structured context helper `logsetup.event` redacts string values.

## Idempotence and restarts

Polling advances the offset after each update, so a restart can at most repeat updates that were being handled. Replies are idempotent screens. Preference toggles repeated by a retried update flip twice; this edge case is accepted for the first version.
