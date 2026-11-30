# 06 Billing (Stars) security audit

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

**Classification: NOT PRODUCTION READY** because there is no durable receipt inbox (L-01).

## Controls verified by review and existing mock tests (MOCKED INTEGRATION, REAL UNIT on SQLite)
Pre-checkout checks user, currency (XTR), amount, payload regex, expiry. Success handler re-validates. Telegram payment charge id is unique and write-once (trigger). Status transitions are guarded. Audit table is append-only. Writes run in `BEGIN IMMEDIATE`. Refund ambiguity stays PROCESSING and is not retried. Refunds are disabled by default.

## Phase 5 limitations re-checked in Phase 8
| Limitation | Still true | Evidence |
| --- | --- | --- |
| No durable receipt inbox | Yes | code read, `app.py` has no billing import, no `successful_payment` handler |
| No live Stars | Yes | no live call anywhere |
| No verified Premium channel | Partly: channel exists and bot admin rights were read-only verified; join flow is mocked | doc 17 |
| No expiration worker deployed | Yes | `run_expiration` not scheduled |
| No multi-worker lease | Yes | `outbox.py` |
| No external-operation recovery | Yes (refund PROCESSING only) | `refunds.py` |
| No refund policy | Yes, not invented | owner decision |
| No production migration validation | Yes | only disposable DB tested |

## Phase 8 additions
- Migration: `billing_store.migrate` run three times on a fresh disposable file DB: idempotent, `integrity_check` ok, `foreign_key_check` empty, foreign_keys on (REAL INTEGRATION on SQLite file).
- Billing history is deliberately not foreign-keyed to `bot_user`, so "Delete my data" does not delete payment records. Retention and privacy policy for that is an **owner decision**.
- No real payment was enabled or attempted.
