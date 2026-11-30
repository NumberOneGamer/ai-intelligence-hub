# 14 Final security and privacy review

Scope: reading of security-critical code at `e6156d5`, re-run of the 16 Phase 8 regression tests, targeted probes and greps. No destructive test, no network test, no production access. Compliance with any law or standard is **not assessed** (no legal or independent assessment exists).

## Phase 8 P0/P1 status

Phase 8 found no P0. One P1.

| Finding | Class | Phase 10 status | Evidence |
| --- | --- | --- | --- |
| L-01 No durable payment receipt inbox | P1 launch blocker | **STILL OPEN** | `app.py` has no billing import or payment handlers; offset set before handling (lines 44 to 54); no inbox table in schema (doc 08) |

## Other Phase 8 findings

| Finding | Status | Evidence |
| --- | --- | --- |
| P8-F01 to F08 | **FIXED AND VERIFIED** (regression test present and passing; fix code present) | 16 tests pass in `security-tests/`; `NO_BLIND_RETRY` in `telegram.py`; `SHARED_HOSTS`; etc. |
| P8-F09 owner lockout | STILL OPEN (owner decision OD-16) | not changed |
| P8-F10 Telegram login replay, dead code | STILL OPEN, login disabled by default | `AIHADM_TELEGRAM_LOGIN=false` |
| P8-F11 rate limit keys on REMOTE_ADDR, no HSTS | STILL OPEN | |
| P8-F12 self-asserted reviewer name | STILL OPEN | |
| P8-F13 LLM prompt injection framing | STILL OPEN, impact limited to PROPOSED claims | |
| P8-F14 fetcher slow-drip, no content-type allowlist | STILL OPEN | |
| P8-F15 ADMIN may grant free Premium | STILL OPEN (OD-17) | `rbac.py` ADMIN has `memberships.change` |
| P8-F16 owner gmail in git author metadata | STILL OPEN (OD-20). Re-checked: 2 of 13 commits carry a personal gmail address as author | `git log --format='%an <%ae>'` |
| P8-F17 channel id in docs | ACCEPTED. Re-checked: public channel id is in doc 17; no private channel id or invite link found in tree or history | scan below |
| P8-F18 SQLite journal mode | STILL OPEN | |
| L-02, L-03, L-04, L-06 | STILL OPEN | doc 02 |
| L-05 refund policy | STILL OPEN as an implemented policy; see OD-06 | |

## Checks performed in Phase 10

| Area | Result | Basis |
| --- | --- | --- |
| Secrets in tree | none found. Patterns: bot token shape, `sk-`, `ghp_`, private key headers, `t.me/+` invite links, `-100` channel ids. Hits were test fixtures, one placeholder, and the public channel id | `git grep` (STATIC ANALYSIS) |
| Secrets in git history | same patterns over all added lines in all commits: only the same fixture and public-id hits | `git log -p --all` grep. Limited to those patterns; not a full secret scanner. High-entropy strings of other shapes NOT checked |
| Committed temp artifacts | none tracked (`.pyc`, `.db`, `.env`, `.zip` absent from `git ls-files`) | |
| SQL injection | queries use bound parameters. Interpolated SQL fragments (`membership.py` `_set_status`, `analytics.py`, `backend.py` column lists, `content.py` placeholders) are built from code constants or `?` placeholders, not user input; export `kind` is looked up in a fixed `EXPORTS` map | MANUAL REVIEW, spot checks, not exhaustive |
| XSS | dashboard output goes through `esc()` (60 call sites in `web.py`) and a CSP of `default-src 'none'` | MANUAL REVIEW plus Phase 8 tests |
| CSRF, sessions | per-session CSRF on all POSTs, token hashed (sha256) at rest, new token per login, SameSite=Strict, idle and absolute timeout | MANUAL REVIEW (`auth.py`, `web.py`) |
| Passwords | scrypt with random salt, constant-time style dummy hash for unknown users | `auth.py` |
| SSRF | https only, port 443, resolved IP must be global, redirects re-validated, DNS pinned, robots.txt respected | `urlsafe.py` docstring and Phase 8 test; not re-probed against live DNS |
| Payment replay | `UNIQUE` payload and charge id, charge-once and status-guard triggers on `billing_payment` | DDL (doc 08); logic MOCKED-tested |
| Entitlement | time-checked on every read | Phase 5/8 reports; code not re-traced in full |
| Premium content protection | public/premium audience separation in publishing; bot shows previews only | tests (MOCKED) |
| Fail-safe config | missing token, admin ids, non-loopback bind and partial premium config all refuse | executed |
| Logs | JSON logging with token redaction, user text never logged | `logsetup.py`; not exhaustively tested |
| Privacy | minimal user record (ADR 0011); retention of billing history on deletion is undecided (OD-08); terms/privacy are an unreviewed draft | docs |
| Audit integrity | append-only triggers on `billing_audit_event`, `pub_history`, `admin_audit`, `admin_role_history`, `admin_note`; none on bot `audit_event` | DDL |
| Dependencies | no third-party packages, so no package CVE surface; Python itself and the host OS are out of scope | import scan |
| `create-owner` prints the generated password to stdout once | design as documented; operator must run it in a private terminal and not capture the output in logs or CI | observed |

## Security readiness verdict

NOT READY for any exposed deployment or real payments: L-01 and the open launch blockers stand, TLS/hosting is undefined, and no independent review or penetration test exists.
