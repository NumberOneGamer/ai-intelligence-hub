# 07 Premium access security audit

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

Scope: `access.py`, `content.py`, `screens.py`, `users.py`, `callbacks.py`.

- Full workflow steps are loaded only when `access.can_read_full(user, level)` is true (MANUAL REVIEW of `content.py`). Free users get the card plus step count.
- Previews return teaser text only; schema comment states full premium material is never stored in `premium_preview`.
- Entitlement is time-checked on read, so a missed expiration worker (L-03) does not extend access.
- Callback enumeration: unknown slugs or ids return a neutral reply (existing tests in `test_content_access.py`, REAL UNIT).
- P8-F15: ADMIN role can grant free Premium. Owner decision.
- Real channel join and ban behaviour: NOT VERIFIED (mocked).
