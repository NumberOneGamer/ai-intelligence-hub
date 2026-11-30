# 13 Secrets and configuration audit

Phase 8, commit inspected: 6f74932 (Phase 7). Python 3.10.12, standard library only.

Legend used in every Phase 8 document. **Verified** = reproduced by an executed probe or test. **Inferred** = concluded from reading code, not executed. **NOT VERIFIED** = could not be checked here. **Mocked** = real code against a fake client or fake HTTP opener. **Live** = talked to a real external service; nothing in Phase 8 is live (the only real Telegram access in the project is read-only `getChat` and `getChatMember`, recorded in Phase 6 doc 17). **Deferred** = known, not fixed, owner decision or later phase. Test classes: REAL UNIT, REAL INTEGRATION, MOCKED INTEGRATION, STATIC ANALYSIS, MANUAL REVIEW, NOT TESTED.

- Method: grep of tree and full git history for token, key, password, private key and URL-with-credentials patterns, and for the private channel id and invite link (STATIC ANALYSIS).
- Result: only fake test fixtures match. No tracked `.env` or `.db`. Env examples are placeholders. Private channel id and invite link absent.
- `Config.require_token` refuses start when premium config is set; publishing `validate` requires admins when enabled (and now `_admin` itself fails closed).
- Public channel id and handle appear in docs: public, P3.
- Not checked: secrets on the future host, secret rotation process, process environment exposure. NOT VERIFIED.
- Phase 8 push credential was taken from the vault for one push to this repo only and not written to any file in the repo.
