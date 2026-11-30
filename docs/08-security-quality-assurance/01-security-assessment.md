# 01 Security assessment

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

## Verdict
No P0 found. No finding is exploitable in the current deployed state, because nothing is deployed, payments are not wired and publishing is disabled by default. Seven P2 and one P3 defects were fixed with regression tests. One P1 launch blocker (L-01) means billing is **NOT PRODUCTION READY**.

## Method
1. Read every module in the four packages that touches identity, money, external calls or user input (MANUAL REVIEW, STATIC ANALYSIS via grep for secrets, SQL string building, subprocess, eval, pickle, shell).
2. Wrote probe scripts that exercised each suspected weakness with real code and fake transports (MOCKED INTEGRATION or REAL UNIT). A suspicion counts as a finding only if the probe reproduced it.
3. Fixed with the smallest change, added a regression test that fails on the old code and passes on the new (confirmed by stashing the fixes and re-running), then re-ran all suites.

## Findings
| ID | Sev | Finding | Status |
| --- | --- | --- | --- |
| P8-F01 | P2 | `PublishingService._admin` authorised any positive integer when the admin allowlist was empty or the config missing (fail open) | Fixed, regression tested |
| P8-F02 | P2 | `TelegramClient.call` blindly retried `sendMessage` after timeout and 5xx, which can post twice | Fixed, regression tested |
| P8-F03 | P2 | `worker.recover_interrupted` reset a SENDING target with no message id to PENDING, so it was re-sent | Fixed, regression tested |
| P8-F04 | P2 | `Outbox.run`: a non-Telegram exception in one job aborted the run and left the job PENDING forever (poison job) | Fixed, regression tested |
| P8-F05 | P2 | CONTRADICTING corroboration marked the claim DISPUTED but left `tool.verification_status` stale, so eligibility could still pass | Fixed, regression tested |
| P8-F06 | P2 | LLM spending cap bypass: no price env meant spend was never counted; cap accepted nan, inf, negative | Fixed, regression tested |
| P8-F07 | P2 | `registrable_domain` treats `evil.vercel.app` and `official.vercel.app` as the same domain, so the S-2 official-domain check could accept an attacker subdomain | Fixed (shared-hosting suffixes added to `SHARED_HOSTS`), regression tested |
| P8-F08 | P3 | `validate_target` accepted non-ASCII, percent-encoded and space hostnames (not exploitable, IPs are still checked); dashboard POST did not reject a negative `Content-Length` | Fixed, regression tested |
| P8-F09 | P2 (design) | Owner login lockout DoS: 5 failures from distinct IPs lock the owner out for 15 minutes; no unlock CLI | Open, owner decision |
| P8-F10 | P3 | `AuthService.login_telegram` data replays inside its 300 s window; function is not routed in `web.py` (dead code) | Open, documented |
| P8-F11 | P3 | Dashboard rate limit keys on `REMOTE_ADDR`; behind a reverse proxy all clients share one key. No HSTS from the app (proxy must add it) | Open, documented |
| P8-F12 | P3 | `verify_claim` human identity is a self-asserted `human:<name>` string (only "ai" is blocked) | Open, documented |
| P8-F13 | P3 | LLM extraction sends raw source text without injection framing; output validation limits impact to bogus PROPOSED claims needing human verification | Open, documented |
| P8-F14 | P3 | Fetcher timeouts are per socket operation, not total (slow-drip); no content-type allowlist | Open, documented |
| P8-F15 | P3 (design) | A memberships ADMIN can grant free Premium; only OWNER can process refunds | Open, owner decision |
| P8-F16 | P3 | Git commit author metadata on the public repo contains the owner's personal gmail address | Open, owner decision |
| P8-F17 | P3 | Public channel id and handle appear in docs (public channel, low risk). Private channel id and invite link are NOT in the repo (verified by grep of tree and history) | Accepted |
| P8-F18 | P3 | SQLite journal mode is `delete`, not WAL; one shared DB file across bot, publisher and dashboard. Fine for one operator, lock contention possible under concurrent writers (busy_timeout is 5000 ms on all three connections) | Open, documented |
| L-01 | P1 launch blocker (not exploitable today) | No durable receipt inbox for payments. `app.py` does not import billing, the dispatcher has no `successful_payment` or `pre_checkout_query` handler, and the polling loop advances `offset` before handling and swallows exceptions, so a crash loses the update | Open, billing NOT PRODUCTION READY |
| L-02 | P2 launch blocker | No multi-worker lease on the billing outbox (two workers could double-process a job) | Open |
| L-03 | P2 launch blocker | No expiration worker deployed (`run_expiration` exists; entitlement is time-checked on every read, so access still ends on time) | Open |
| L-04 | P2 launch blocker | No external-operation recovery for ambiguous refund or provisioning calls beyond leaving them PROCESSING | Open |
| L-05 | owner | No refund policy. Refund processing is disabled by default. Not invented | Open, owner decision |
| L-06 | P2 launch blocker | No production migration validation on a real production-like copy; migrations were tested on disposable DBs only | Open |


## Positive controls verified
- Pre-checkout and success validation of user, currency, amount, payload format and expiry (MANUAL REVIEW; mock tests exist from Phase 5).
- Charge id unique and write-once by trigger; append-only audit; `BEGIN IMMEDIATE` transactions; refund ambiguity leaves PROCESSING and is never retried.
- SSRF classification blocks private, loopback, link-local, CGNAT, NAT64, 6to4, Teredo, IPv4-mapped, decimal, hex and octal hosts (REAL UNIT probe). 192.88.99.1 is classed public (deprecated 6to4 anycast, harmless).
- Dashboard: CSRF, XSS escaping, parameterised SQL, open redirect, security headers, cookie flags, RBAC and CSV formula neutralisation are covered by existing tests (126, pass).
- No real credentials in the tree or git history. `.gitignore` covers `.env*`, `*.pem`, `*.key`, `*.db`.
- Premium workflow steps are only returned when `access.can_read_full` is true; previews are teaser text only.

## Not verified
Real Telegram behaviour for payments, join requests and posts; production deployment config, TLS and reverse proxy; PostgreSQL (ADR 0004 is Proposed, SQLite only here); load behaviour at real scale.
