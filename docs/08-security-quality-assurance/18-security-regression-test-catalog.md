# 18 Security regression test catalog

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

File: `security-tests/test_phase8_regressions.py` (16 tests). Run: `cd security-tests && python3 -m unittest discover -s .`

| Test | Finding | Class |
| --- | --- | --- |
| P8F01PublishingFailsClosed (3 tests) | P8-F01 | REAL UNIT |
| P8F02NoBlindSendMessageRetry (3 tests) | P8-F02 | MOCKED INTEGRATION (fake HTTP opener, not Telegram) |
| P8F03RecoveryDoesNotResend | P8-F03 | REAL UNIT |
| P8F04PoisonOutboxJob | P8-F04 | REAL UNIT (fake client) |
| P8F05DisputedClaimUpdatesToolStatus | P8-F05 | REAL UNIT |
| P8F06LlmSpendingCap (2 tests) | P8-F06 | MOCKED INTEGRATION (fake LLM transport) |
| P8F07SharedHostsAreNotOfficial (2 tests) | P8-F07 | REAL UNIT |
| P8F08HostnameAndBodyHardening (3 tests) | P8-F08 | REAL UNIT |

Other classes used in Phase 8: STATIC ANALYSIS (secret and pattern grep, doc 13), MANUAL REVIEW (billing, premium gating, RBAC, doc 06, 07), NOT TESTED (load, real Telegram, production migration, proxy and TLS).
