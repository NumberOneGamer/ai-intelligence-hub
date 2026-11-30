# 17 Remediation log

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

| Finding | File changed | Change | Test |
| --- | --- | --- | --- |
| P8-F01 | `publishing/aihpub/service.py` | `_admin` denies when allowlist empty or config missing | `P8F01PublishingFailsClosed` |
| P8-F02 | `telegram-bot/aihbot/telegram.py` | `NO_BLIND_RETRY` (sendMessage): retry only on 429 | `P8F02NoBlindSendMessageRetry` |
| P8-F03 | `publishing/aihpub/worker.py`, `publishing/tests/test_scheduling.py` | interrupted SENDING target without message id becomes UNCERTAIN, job UNCERTAIN, publication PUBLISH_FAILED, history event `JOB_RECOVERED_UNCERTAIN` | `P8F03RecoveryDoesNotResend`, updated `test_interrupted_worker_recovery` |
| P8-F04 | `telegram-bot/aihbot/outbox.py` | catch unexpected exceptions per job, retry or fail it | `P8F04PoisonOutboxJob` |
| P8-F05 | `research-engine/aih/claims.py` | `refresh_tool_status` after contradiction | `P8F05...` |
| P8-F06 | `research-engine/aih/llm.py` | finite positive cap required; unknown or negative cost marks cap used | `P8F06LlmSpendingCap` |
| P8-F07 | `research-engine/aih/sources.py` | shared-hosting suffixes added to `SHARED_HOSTS` | `P8F07SharedHostsAreNotOfficial` |
| P8-F08 | `research-engine/aih/urlsafe.py`, `admin-dashboard/aihadmin/web.py` | hostname charset check; negative Content-Length returns 400 | `P8F08HostnameAndBodyHardening` |

No business rule, price, duration or refund policy changed. No payment enabled. Nothing published. Not fixed on purpose (owner decisions or later phases): P8-F09 to F18, L-01 to L-06.

Behaviour changes the owner should know: bot `sendMessage` is now at-most-once on timeouts and 5xx; official sources on shared hosting suffixes need a declared prefix; an interrupted publish needs operator reconciliation.
