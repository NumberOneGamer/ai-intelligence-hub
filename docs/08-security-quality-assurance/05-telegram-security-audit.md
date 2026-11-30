# 05 Telegram security audit

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

Scope: `telegram.py`, `app.py`, `handlers.py`, `callbacks.py`, `admin.py`, `membership.py`, `provisioning.py`.

- Token is redacted from errors and logs (`redact`); test fixtures use fake tokens only. STATIC ANALYSIS found no real token in tree or history.
- Callback data is parsed defensively; unknown callbacks return a neutral reply (existing tests).
- P8-F02 (fixed): `sendMessage` no longer retries after timeout or 5xx, only after 429. This also affects ordinary bot replies: a transient 5xx now loses a reply instead of possibly duplicating it. That tradeoff (at-most-once for messages) is an **owner decision** if at-least-once is preferred for non-channel replies. Test: `P8F02NoBlindSendMessageRetry` (MOCKED INTEGRATION, fake opener).
- P8-F04 (fixed): poison outbox job. Test: `P8F04PoisonOutboxJob` (REAL UNIT with fake client).
- L-01: the dispatcher handles only `message` text and `callback_query`. `pre_checkout_query`, `successful_payment`, `chat_join_request`, `chat_member` have no wired handlers. The polling loop advances `offset` before `handle_update` and swallows exceptions, so a crash drops that update.
- Real Telegram behaviour: NOT VERIFIED (mocked only). Bot admin rights in both channels were confirmed read-only in Phase 6 doc 17.
