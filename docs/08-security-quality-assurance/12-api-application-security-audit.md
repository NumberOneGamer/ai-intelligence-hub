# 12 API and application security audit

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

- No third-party web framework. Dashboard is stdlib WSGI with an explicit route table, method checks (PUT returns 405, HEAD handled), body size limit, negative length now rejected (P8-F08).
- Input validation: allowlists for enum fields, parameterised SQL, output escaping.
- Error handling: internal exceptions return a generic 500 and a log line (verified by existing test).
- Headers: CSP, X-Frame-Options, nosniff, referrer policy present (existing tests).
- Open: P8-F10, F11, F14.
- Fuzzing, load and TLS tests: NOT TESTED.
