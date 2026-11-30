# 20 Production readiness assessment

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

| Area | Decision | Reason |
| --- | --- | --- |
| Billing (Stars) | **NOT PRODUCTION READY** | L-01 no durable receipt inbox; L-02 to L-06 |
| Premium access | NOT READY | depends on billing and live channel join flow (mocked) |
| Publishing | NOT READY for live posts | needs UNCERTAIN reconciliation action, live channel test, owner switch |
| Research Engine | Ready for internal, offline, human-verified use | P2 defects fixed; LLM and fetcher never run live here |
| Admin dashboard | NOT READY to expose | needs TLS proxy, decision on P8-F09, F11, never run on a real host |
| Free bot (no payments, no publishing) | Closest to ready, but not verified live | mocked only |

Launch blockers: L-01 (P1), L-02, L-03, L-04, L-06, plus a live end-to-end test with an owner-approved tiny payment and a live channel post in a later phase. Residual risks are listed in doc 02 and doc 01.

Nothing was deployed, nothing was published, no payment was made in Phase 8.
