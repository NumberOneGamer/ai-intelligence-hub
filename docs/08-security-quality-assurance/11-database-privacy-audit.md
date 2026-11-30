# 11 Database and privacy audit

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

- Data held about end users: Telegram id, first and last seen, status, preferred categories, pricing preference (minimisation per ADR 0011, accepted).
- Migrations: bot billing migrate x3 on fresh file DB idempotent, integrity ok, no FK violations (REAL INTEGRATION). Upgrade from an older snapshot DB: NOT TESTED beyond idempotent re-run. Production migration: NOT TESTED (L-06).
- PRAGMAs: foreign_keys on, busy_timeout 5000 ms, journal_mode delete (all three packages open the same way). WAL not enabled (P8-F18).
- "Delete my data" removes the bot user and preferences; billing history is kept by design (owner decision on retention, GDPR style erasure vs financial record keeping).
- Logs: structured JSON, token redacted, credentials dropped from research logs (existing test `test_logs_drop_credentials`). Telegram ids appear in logs (P3, document).
- P8-F16: owner personal email in commit metadata. Rewriting history is destructive and was not done. Owner decision.
- No PII or secrets in tracked files (STATIC ANALYSIS).
