# 16 Performance and reliability results

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

- Dashboard suite runs 126 tests in about 41 s including password hashing cost; no regression.
- Reliability fixes: poison job isolation (P8-F04), no blind retry of sends (P8-F02), interrupted job handling (P8-F03).
- Failure scenarios probed (REAL UNIT or MOCKED INTEGRATION): network timeout on send, 502 on send, poison outbox payload, crash mid-send, repeated migration, contradictory evidence.
- Not tested: load, concurrency with two real processes against one DB (L-02, P8-F18), DB-locked behaviour under contention, long-running soak, memory growth, real network latency. Rate limiter under flood: NOT TESTED.
- Observability: JSON logs with redaction; no metrics endpoint, alerting or health check for the bot or worker (documented gap).
