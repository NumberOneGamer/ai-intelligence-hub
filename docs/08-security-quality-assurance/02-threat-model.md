# 02 Threat model (STRIDE)

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

Assets: owner and admin accounts, Stars payment records and entitlements, premium content and channel access, channel posting rights (bot is admin in both channels), the research database, the LLM budget, user data (Telegram id and preferences).

Trust boundaries: Telegram to bot; bot and publisher to Telegram API; dashboard to browser; research fetcher to the internet; research engine to LLM provider; repo to the public.

Likelihood and impact are folded into severity (P0 critical, P1 high, P2 medium, P3 low). Verification column of each threat is the finding id and the test in doc 18.

| ID | STRIDE | Threat | Findings | Controls | Severity | Mitigation status | Residual risk |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T-01 | Spoofing | Attacker acts as admin in publishing API | P8-F01 | Allowlist, fail closed | P2 | Fixed | Low |
| T-02 | Spoofing | Owner lockout via distributed failed logins | P8-F09 | Lockout, rate limit | P2 | Open (owner decision) | Medium |
| T-03 | Spoofing | Forged payment update to bot | L-01 | Webhook not used; long polling over TLS with token | P1 launch | Open until receipt inbox exists | Medium |
| T-04 | Tampering | Duplicate channel post after ambiguous send | P8-F02, P8-F03 | No blind retry, UNCERTAIN state | P2 | Fixed | Low |
| T-05 | Tampering | Attacker subdomain accepted as official source | P8-F07 | Shared-host path prefix rule | P2 | Fixed | Low |
| T-06 | Tampering | Disputed claim still publishable | P8-F05 | Refresh tool status on contradiction | P2 | Fixed | Low |
| T-07 | Repudiation | Admin action without trace | none | Append-only audit logs (billing, publishing history, dashboard audit) | P3 | Controls verified by review | Low |
| T-08 | Repudiation | Self-asserted verifier identity | P8-F12 | None yet | P3 | Open | Low |
| T-09 | Information disclosure | Premium content leaks to non-members | none | can_read_full gate, teaser-only previews | P2 | Verified by review and existing tests | Low |
| T-10 | Information disclosure | Private channel id or invite link in public repo | P8-F17 | Grep of tree and history: absent | P3 | Verified absent | Low |
| T-11 | Information disclosure | Owner email in git metadata | P8-F16 | None | P3 | Open | Low |
| T-12 | Denial of service | LLM spend runaway | P8-F06 | Finite positive cap, fail closed | P2 | Fixed | Low |
| T-13 | Denial of service | Poison outbox job blocks queue | P8-F04 | Per-job exception handling | P2 | Fixed | Low |
| T-14 | Denial of service | Slow client / negative Content-Length on dashboard | P8-F08, P8-F14 | Body limit, 400 on negative | P3 | Partly fixed | Low |
| T-15 | Denial of service | DB lock contention | P8-F18 | busy_timeout 5000 | P3 | Open | Low |
| T-16 | Elevation of privilege | SSRF through research fetcher | none | IP classification, per-request resolve, hostname charset check | P1 if present | Verified by probe | Low |
| T-17 | Elevation of privilege | Admin grants free Premium | P8-F15 | RBAC | P3 | Open (owner decision) | Low |
| T-18 | Elevation of privilege | Prompt injection steers extraction | P8-F13 | Quote must exist in source, PROPOSED only, human verification | P3 | Open, limited impact | Low |
| T-19 | Tampering | Double processing of billing outbox by two workers | L-02 | None | P2 launch | Open | Medium |
| T-20 | Tampering | Payment accepted but premium not granted (lost update) | L-01 | None yet | P1 launch | Open | High until fixed |

Residual risk for every row marked Open is in doc 20. Threat T-20 and T-03 are the reason billing is not production ready.
