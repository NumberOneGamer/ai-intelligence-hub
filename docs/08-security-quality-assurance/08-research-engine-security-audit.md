# 08 Research Engine security audit (SSRF, injection)

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

- SSRF: scheme https only, port 443 only, no credentials in URL, no IP literal hosts, DNS result classified per request and connection pinned to the validated IP, redirects re-validated. Probe covered NAT64, 6to4, Teredo, mapped, decimal, hex, octal forms (REAL UNIT; all blocked).
- P8-F08 (fixed): hostname charset check. Test `P8F08...test_unusual_hostnames_rejected`.
- P8-F07 (fixed): shared-hosting suffixes. Test `P8F07...` (REAL UNIT). Consequence: an official source on one of these suffixes now needs a declared `official_repo_prefixes` entry (fail closed). Check data in `research-data/tools/*.json` if a vendor site lives on one (NOT VERIFIED which, if any).
- P8-F05 (fixed): contradiction refreshes tool status.
- P8-F06 (fixed): LLM cap. If prices are not configured, the first successful call marks the cap used, so extra calls are refused. Test `P8F06...` (MOCKED INTEGRATION).
- P8-F12, F13, F14 (open P3).
- SQL: parameterised throughout (STATIC ANALYSIS). Schema triggers protect immutable rows.
- No live LLM or internet fetch was performed.
