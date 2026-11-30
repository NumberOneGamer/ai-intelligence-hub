# 10 Admin and analytics security audit

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

- 126 existing tests pass (REAL UNIT): CSRF, XSS, SQL injection, open redirect, headers, cookies, RBAC, CSV formula injection (`safe_cell`), error pages hide internals ("unhandled error" test prints a trace to stderr only; response is generic).
- Analytics use synthetic data only. Real metrics NOT VERIFIED.
- Findings: P8-F08 (fixed), F09, F10, F11, F15 (open).
- Exports: formula injection neutralised. Large exports: NOT TESTED at scale.
- No HSTS from the app. TLS and HSTS must come from the proxy (NOT VERIFIED, not deployed).
