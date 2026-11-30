# 04 Authentication and authorization audit

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

Scope: dashboard `auth.py`, `rbac.py`, `web.py`, `backend.py`; bot `admin.py`; publishing `service.py`.

## Verified (REAL UNIT, existing 126 dashboard tests plus Phase 8 probes)
- Passwords hashed with a salted slow KDF; session ids random; cookies HttpOnly, SameSite, Secure when configured; CSRF token on every POST; role checks centralised in `rbac.py`; audit entries for admin actions.
- Lockout after 5 failures per account and 30 per IP.

## Findings
- P8-F01 (fixed): publishing `_admin` failed open. Test: `P8F01PublishingFailsClosed` (REAL UNIT).
- P8-F08 (fixed): negative Content-Length now returns 400. Test: `P8F08...test_negative_content_length_is_400` (REAL UNIT). The claim that the old behaviour could hang under the real wsgiref server is **inferred, NOT VERIFIED**.
- P8-F09 (open): remote lockout of the owner for 15 minutes; no CLI unlock. Probe reproduced it. Options for the owner: key the lockout on account plus IP, add a CLI `unlock` command, or accept and document.
- P8-F10, F11, F12, F15 (open, P3). See doc 01.

## Not verified
Behaviour behind a real reverse proxy; session handling over real TLS.
