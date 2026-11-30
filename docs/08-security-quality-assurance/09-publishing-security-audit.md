# 09 Publishing security audit

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

Publishing is disabled by default (`AIH_PUB_ENABLED` unset) and nothing was posted in Phase 8.

- P8-F01 (fixed), P8-F02 (fixed), P8-F03 (fixed). Tests in `security-tests/test_phase8_regressions.py` (REAL UNIT and MOCKED INTEGRATION).
- P8-F03 behaviour change: a job interrupted during send is now UNCERTAIN and the publication shows PUBLISH_FAILED until an operator reconciles. The older test in `publishing/tests/test_scheduling.py` that expected an automatic re-send was changed to expect UNCERTAIN and zero sends. This is a deliberate correction of a rule violation (no blind retry of an ambiguous external operation), not a business-rule change. The operator reconciliation action itself is not built. NOT VERIFIED how an operator resolves UNCERTAIN in the dashboard today.
- Eligibility gates (verification, disputed claims, premium vs public channel separation) reviewed. Premium content to the public channel is blocked by target validation (MANUAL REVIEW plus existing tests).
- Real channel posting: NOT TESTED (not authorised for Phase 8).
